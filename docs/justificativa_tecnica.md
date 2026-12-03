# EduConnect — Justificativa Técnica

Este documento explica as principais decisões de modelagem e persistência do EduConnect e a regra do case que cada uma representa. A cadeia seguida foi:

**problema de negócio → modelo ER → modelo relacional → restrições do banco → operações SQL → comportamento da API.**

Documentos relacionados: [Modelo Entidade-Relacionamento](Modelo_Entidade-Relacionamento.docx), [Modelo Relacional](Modelo_Relacional.docx) e o script [`script_educonnect.sql`](../script_educonnect.sql).

---

## 1. Entidades: por que existem três tabelas

| Tabela | Regra do case que a exige | Problema que evita |
|---|---|---|
| `participante` | "Participantes precisam estar cadastrados para realizar inscrições." | Inscrições soltas, sem identidade, como nas planilhas atuais; impossibilidade de consultar o histórico de uma pessoa. |
| `evento` | Título, período, capacidade máxima e situação são dados próprios do evento. | Repetir título, datas e capacidade em cada inscrição (redundância e inconsistência). |
| `inscricao` | Um participante se inscreve em vários eventos e um evento recebe vários participantes (N:N). | Guardar uma lista de participantes dentro de `evento` (ou de eventos dentro de `participante`), o que quebra a 1ª forma normal e impede chaves estrangeiras. |

`inscricao` é a **entidade associativa** que resolve o N:N em dois relacionamentos 1:N. Ela também carrega um atributo próprio da relação, a `situacao` (`CONFIRMADA` ou `CANCELADA`), que não pertence nem ao participante nem ao evento. Por isso ela é uma entidade e não apenas uma tabela de ligação.

## 2. Atributos e tipos de dados

- **Identificadores** `BIGINT UNSIGNED AUTO_INCREMENT`: chave substituta curta, estável e sem significado de negócio. Não negativos, com folga de crescimento.
- **`participante.email` — `VARCHAR(254)`**: 254 é o tamanho máximo de um endereço de e-mail válido. É `UNIQUE` porque identifica a pessoa no negócio (evita cadastro duplicado).
- **`participante.nome` — `VARCHAR(180)`** e **`evento.titulo` — `VARCHAR(180)`**: texto de tamanho variável, obrigatório (`NOT NULL`).
- **`evento.data_inicio` / `data_fim` — `DATETIME`**: o case fala em "período de realização", que exige data e horário.
- **`evento.capacidade_maxima` — `INT UNSIGNED`**: quantidade inteira, nunca negativa; o `CHECK > 0` descarta zero.
- **`situacao` — `VARCHAR(20)` + `CHECK (... IN (...))`**: o domínio é fechado e vem do case. Foi usado `CHECK` em vez de `ENUM` porque a regra fica explícita, nomeada (`chk_evento_situacao`, `chk_inscricao_situacao`) e legível no script.

## 3. Cardinalidades

- `PARTICIPANTE (1) — (N) INSCRICAO`: um participante pode ter nenhuma, uma ou várias inscrições; cada inscrição pertence a exatamente um participante.
- `EVENTO (1) — (N) INSCRICAO`: um evento pode ter nenhuma, uma ou várias inscrições; cada inscrição pertence a exatamente um evento.

"Nenhuma" é permitido nos dois lados porque o case prevê eventos sem inscrição e participantes recém-cadastrados. O lado "exatamente um" é garantido pelas colunas `id_participante` e `id_evento` serem `NOT NULL` com chave estrangeira.

## 4. Chaves e restrições

| Restrição | Onde | Regra de negócio / problema evitado |
|---|---|---|
| `PRIMARY KEY` | as três tabelas | Identifica cada registro de forma única e não nula. |
| `UNIQUE (email)` | `participante` | Duas pessoas (ou duas vezes a mesma) com o mesmo e-mail. |
| `FOREIGN KEY ... ON DELETE/UPDATE RESTRICT` | `inscricao → participante` e `inscricao → evento` | Inscrição para participante ou evento inexistente. `RESTRICT` impede apagar quem já tem histórico, coerente com a decisão de preservar inscrições canceladas. |
| `CHECK (capacidade_maxima > 0)` | `evento` | Evento sem vaga alguma. |
| `CHECK (data_fim >= data_inicio)` | `evento` | Período incoerente. |
| `CHECK (situacao IN ...)` | `evento` e `inscricao` | Estados fora do domínio do case. |
| `NOT NULL` | todos os atributos de negócio | Registros incompletos. |

A API também valida (Pydantic), mas essas regras **não dependem dela**: uma carga direta no banco, outro serviço ou um erro de código esbarram nas mesmas restrições.

## 5. Impedir inscrição válida duplicada (coluna gerada)

**Regra:** "Um participante não poderá possuir mais de uma inscrição válida no mesmo evento." Ao mesmo tempo, o histórico de cancelamentos deve ser preservado, e a pessoa pode se inscrever de novo depois de cancelar.

Um `UNIQUE (id_participante, id_evento)` simples **não serve**: impediria registrar uma segunda inscrição depois de uma cancelada, ou obrigaria apagar o histórico.

**Solução:** coluna gerada e armazenada na tabela `inscricao`:

```sql
id_evento_ativo BIGINT UNSIGNED GENERATED ALWAYS AS (
    CASE WHEN situacao = 'CONFIRMADA' THEN id_evento ELSE NULL END
) STORED,
CONSTRAINT uq_inscricao_ativa UNIQUE (id_participante, id_evento_ativo)
```

- Inscrição `CONFIRMADA`: a coluna vale o `id_evento`, e o par é único. Uma segunda confirmada para o mesmo participante e evento é rejeitada pelo MySQL.
- Inscrição `CANCELADA`: a coluna vale `NULL`. No MySQL, `NULL` pode se repetir em índice `UNIQUE`, então quantos cancelamentos forem necessários ficam registrados.

Assim a regra "no máximo uma inscrição válida" é garantida **pelo próprio banco**, inclusive em requisições simultâneas, e a operação repetida pelo mesmo participante não gera duplicata. A coluna é um recurso de implementação física, não um atributo conceitual do modelo.

## 6. Capacidade, concorrência e atomicidade

**Regra:** a quantidade de confirmadas não pode ultrapassar a capacidade; com uma vaga restante e várias tentativas simultâneas, só uma pode ser confirmada.

Uma restrição `CHECK` não consegue olhar outras linhas, então "total de confirmadas ≤ capacidade" não pode ser declarada diretamente na tabela. A alternativa seria um gatilho (trigger); foi adotada a **transação com bloqueio de linha**, que é mais explícita e testável pela API:

1. `START TRANSACTION` (implícito no conector, com `commit`/`rollback` explícitos).
2. `SELECT ... FROM evento WHERE id_evento = ? FOR UPDATE`: bloqueia a linha do evento. Duas inscrições para o mesmo evento passam a ser **serializadas**; a segunda só prossegue depois do `COMMIT`/`ROLLBACK` da primeira.
3. Com o bloqueio, a API valida: evento existe, está `ABERTO`, participante existe, não há inscrição confirmada duplicada, e `COUNT(confirmadas) < capacidade_maxima`.
4. `INSERT` da inscrição e `COMMIT`. Qualquer falha dispara `ROLLBACK`, sem estado parcial.

Sem o `FOR UPDATE`, duas requisições leriam "1 vaga restante" ao mesmo tempo e ambas inseririam (condição de corrida). Bloquear a linha do **evento** (e não só contar) é o que torna a checagem de capacidade segura.

O mesmo critério vale para o **cancelamento**: o evento é bloqueado antes de alterar a inscrição, na mesma ordem de bloqueios (evento, depois inscrição), o que evita deadlock entre inscrever e cancelar. A vaga é "devolvida" porque a capacidade é sempre calculada pela **contagem de confirmadas**, e não por um contador armazenado que poderia ficar dessincronizado.

As mudanças de situação do evento (abrir, encerrar, cancelar) também usam `FOR UPDATE`, para que a leitura da situação atual e a alteração não sejam atropeladas por uma inscrição simultânea.

Como rede de segurança, se o `UNIQUE` do banco barrar uma duplicata que escapou da checagem, a API converte o erro de integridade em resposta `409`, não em erro interno.

**Evidência:** `teste_concorrencia.py` dispara requisições simultâneas em dois cenários: (1) evento de 1 vaga com 2 participantes diferentes, e (2) o mesmo participante repetindo a inscrição 5 vezes. Em ambos, o banco deve terminar com exatamente 1 inscrição confirmada.

## 7. Consultas e custo

- A contagem de confirmadas por evento é feita **no banco** (`COUNT ... GROUP BY`), sem trazer linhas para a aplicação contar.
- `INDEX idx_inscricao_evento_situacao (id_evento, situacao)` atende diretamente o filtro mais frequente: confirmadas de um evento (checagem de vaga e relatórios).
- O índice do `UNIQUE (id_participante, id_evento_ativo)` também atende buscas por participante. Existe ainda `idx_inscricao_participante (id_participante)`, que é parcialmente redundante com esse índice; foi mantido por clareza e não prejudica a correção.
- As chaves estrangeiras são indexadas, o que acelera as junções `inscricao ⋈ participante` e `inscricao ⋈ evento`.

## 8. Relação entre regras do case e mecanismos

| Regra do case | Mecanismo no banco | Mecanismo na API |
|---|---|---|
| Participante cadastrado para se inscrever | FK `fk_inscricao_participante` | 404 se não existir |
| Somente eventos abertos recebem inscrição | `CHECK` do domínio de `situacao` | Valida `ABERTO` sob `FOR UPDATE`; 409 caso contrário |
| Uma inscrição válida por participante e evento | `uq_inscricao_ativa` (coluna gerada) | Checagem prévia + 409 (também em `IntegrityError`) |
| Confirmadas ≤ capacidade | `capacidade_maxima > 0` | Contagem sob `FOR UPDATE`; 409 "sem vagas" |
| Cancelar devolve a vaga | Histórico preservado, `id_evento_ativo` vira `NULL` | `UPDATE` de situação (sem `DELETE`); capacidade = contagem |
| Última vaga disputada | Serialização por lock de linha | Transação com `FOR UPDATE` |
| Operação repetida não duplica | Unicidade da inscrição ativa | 409 sem criar nova linha |
| Situações de evento | `chk_evento_situacao` | Transições `abrir`, `encerrar` e `cancelar` validadas |

## 9. Decisões e limites assumidos

- **Cancelar ou encerrar um evento não altera as inscrições existentes.** Elas permanecem registradas como histórico; o evento deixa de receber novas inscrições porque deixa de estar `ABERTO`.
- **"Eventos sem nenhuma inscrição"** considera eventos sem nenhuma linha em `inscricao` (inclusive canceladas).
- **Não há exclusão física** de participantes, eventos ou inscrições: as chaves estrangeiras usam `RESTRICT` e o cancelamento é lógico. Essa é uma escolha deliberada para preservar a rastreabilidade.
- **Conexão por requisição**: cada operação abre e fecha a própria conexão, o que mantém cada transação isolada e simples. Um pool de conexões seria a evolução natural em produção.
