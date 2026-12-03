# EduConnect
### Sistema de gerenciamento de eventos acadêmicos

API REST em **FastAPI** com persistência em **MySQL 8**, desenvolvida para a Avaliação Final Prática de **Sistemas de Banco de Dados I** (Case 04 — Inscrições em Eventos Acadêmicos).

O foco do projeto é a **integridade dos dados**: as regras de negócio são representadas no próprio banco (chaves, `UNIQUE`, `CHECK`, coluna gerada) e a API usa **transações com bloqueio de linha** para que a capacidade de um evento nunca seja ultrapassada, mesmo com inscrições simultâneas.

---

## Como executar

**Pré-requisito:** Docker (Docker Desktop no Windows/macOS) com o Compose.

```bash
git clone https://github.com/iracycatolica2026-sys/EDUCONNECT.git
cd EDUCONNECT
docker compose up
```

Não é necessário criar `.env` nem instalar nada além do Docker. O Compose sobe o MySQL, cria o banco executando `script_educonnect.sql` automaticamente na primeira inicialização e só inicia a API depois que o banco estiver saudável.

| O quê | Endereço |
|---|---|
| Documentação interativa (Swagger) | http://localhost:8000/docs |
| Painel visual | http://localhost:8000/painel |
| API | http://localhost:8000 |
| MySQL (acesso externo, opcional) | `localhost:3307` |

Para parar: `Ctrl+C` (ou `docker compose down`).

**Recriar o banco do zero** (apaga os dados e reexecuta o script SQL):

```bash
docker compose down -v
docker compose up
```

> O script de criação só roda quando o volume do MySQL está vazio. Se você alterar o `script_educonnect.sql`, use `docker compose down -v`.

---

## Regras de negócio implementadas

1. Participantes precisam estar cadastrados para se inscrever.
2. Um participante pode se inscrever em vários eventos.
3. Eventos têm título, período, capacidade máxima e situação: `PLANEJADO`, `ABERTO`, `ENCERRADO` ou `CANCELADO`.
4. Somente eventos `ABERTO` recebem inscrições.
5. Um participante não pode ter mais de uma inscrição `CONFIRMADA` no mesmo evento (garantido pelo banco).
6. Inscrições confirmadas nunca ultrapassam a capacidade (transação + `SELECT ... FOR UPDATE`).
7. Cancelar uma inscrição devolve a vaga e preserva o histórico (a inscrição vira `CANCELADA`, não é apagada).
8. Se várias pessoas disputam a última vaga, apenas uma é confirmada.
9. Repetir a mesma inscrição não gera duplicata (a API responde `409`).

---

## Endpoints

| Método | Rota | Descrição |
|---|---|---|
| GET | `/` | Verifica se a API está no ar |
| POST | `/participantes/` | Cadastra participante (e-mail único) |
| GET | `/participantes/` | Lista participantes |
| GET | `/participantes/{id}/inscricoes` | Inscrições de um participante |
| POST | `/eventos/` | Cadastra evento (`PLANEJADO` por padrão, ou `ABERTO`) |
| GET | `/eventos/` | Lista todos os eventos |
| GET | `/eventos/disponiveis` | Eventos `ABERTO` com vagas restantes |
| PATCH | `/eventos/{id}/abrir` | `PLANEJADO` → `ABERTO` |
| PATCH | `/eventos/{id}/encerrar` | `ABERTO` → `ENCERRADO` |
| PATCH | `/eventos/{id}/cancelar` | `PLANEJADO`/`ABERTO` → `CANCELADO` |
| GET | `/eventos/{id}/participantes` | Participantes inscritos no evento |
| POST | `/inscricoes/` | Realiza uma inscrição |
| PATCH | `/inscricoes/{id}/cancelar` | Cancela uma inscrição e libera a vaga |
| GET | `/relatorios/eventos/capacidade` | Confirmados e vagas restantes por evento |
| GET | `/relatorios/eventos/sem-inscricoes` | Eventos sem nenhuma inscrição |
| GET | `/relatorios/participantes/multiplos-eventos` | Participantes inscritos em mais de um evento |
| GET | `/relatorios/eventos/capacidade-esgotada` | Eventos que atingiram a capacidade máxima |

**Códigos de resposta de negócio:** `201` criado, `400` dado inválido, `404` não encontrado, `409` conflito de regra (evento fechado, sem vagas, inscrição duplicada, transição de situação inválida), `422` corpo da requisição inválido.

---

## Collection do Insomnia

O arquivo [`educonnect_insomnia.json`](educonnect_insomnia.json) contém todas as rotas, organizadas em pastas, com exemplos de corpo prontos para teste.

1. No Insomnia: **Application → Import** (ou *Import/Export*) e selecione `educonnect_insomnia.json`.
2. Os endereços já apontam para `http://localhost:8000`; não é preciso configurar variáveis ou ambientes.
3. Com a API no ar, execute as pastas em ordem. A pasta **05 – Demonstração: última vaga** mostra a regra principal do case passo a passo, e a pasta **06 – Cenários de erro** mostra as respostas `404`, `409`, `400` e `422`.

---

## Dados de demonstração

O script SQL já cria:

- 3 participantes (ids 101, 102 e 103);
- eventos 1 a 3: `ABERTO`, 60 vagas, com uma inscrição confirmada cada;
- evento 4: **Workshop Última Vaga** — `ABERTO` com **1 vaga**, para demonstrar a disputa pela última vaga;
- evento 5: **Palestra de Segurança da Informação** — `PLANEJADO`, para demonstrar `PATCH /eventos/5/abrir`. O evento 5 também aparece em "eventos sem inscrições", assim como o 4.

---

## Teste de concorrência

Com os containers em execução:

```bash
docker compose exec api python teste_concorrencia.py
```

O teste cria seus próprios dados e dispara requisições simultâneas em dois cenários:

1. **Última vaga:** evento de 1 vaga e 2 participantes diferentes — exatamente 1 inscrição é confirmada.
2. **Operação repetida:** o mesmo participante envia a inscrição 5 vezes ao mesmo tempo — exatamente 1 inscrição é confirmada.

O resultado esperado termina com `SUCESSO`.

---

## Banco de dados

Três tabelas: `participante`, `evento` e `inscricao` (entidade associativa do relacionamento N:N).

- `PRIMARY KEY` em todas, `UNIQUE (email)` em `participante`.
- `FOREIGN KEY ... RESTRICT` de `inscricao` para `participante` e `evento`.
- `CHECK` para capacidade > 0, `data_fim >= data_inicio` e domínios de `situacao`.
- Coluna gerada `id_evento_ativo` + `UNIQUE (id_participante, id_evento_ativo)`: garante uma única inscrição confirmada por participante e evento, mas permite vários cancelamentos no histórico.
- Índice `(id_evento, situacao)` para a contagem de vagas.

Script completo: [`script_educonnect.sql`](script_educonnect.sql) (estrutura, restrições, dados iniciais e consultas de demonstração).

---

## Documentação do projeto

Na pasta [`docs/`](docs/):

- [Modelo Entidade-Relacionamento](docs/Modelo_Entidade-Relacionamento.docx) (com o diagrama em [`diagrama_mer.png`](docs/diagrama_mer.png))
- [Modelo Relacional](docs/Modelo_Relacional.docx)
- [Justificativa técnica](docs/justificativa_tecnica.md) — decisões de modelagem, chaves, restrições, transações e concorrência, ligadas a cada regra do case.

---

## Estrutura do projeto

```text
EDUCONNECT/
├── app/
│   ├── routers/          # rotas: participantes, eventos, inscricoes, relatorios
│   ├── schemas/          # validação de entrada (Pydantic)
│   ├── services/         # regras transacionais de inscrição e cancelamento
│   ├── database.py       # conexão com o MySQL
│   └── main.py
├── docs/                 # MER, modelo relacional, diagrama e justificativa técnica
├── frontend/             # painel visual (HTML/CSS/JS)
├── script_educonnect.sql # criação e inicialização do banco
├── educonnect_insomnia.json
├── teste_concorrencia.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env.example          # só para rodar a API fora do Docker
```

---

## Executar a API fora do Docker (opcional)

Útil para desenvolvimento. Mantenha o MySQL do Compose rodando (`docker compose up mysql`) e:

```bash
cp .env.example .env     # ajuste as credenciais (mesmas do docker-compose.yml)
python -m venv venv
venv\Scripts\activate    # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

---

## Tecnologias

Python 3.12 · FastAPI · MySQL 8.0 (InnoDB) · mysql-connector-python · Pydantic · Docker e Docker Compose · HTML/CSS/JavaScript (painel).

---

**Disciplina:** Sistemas de Banco de Dados I — **Projeto:** EduConnect
