# EduConnect
### Plataforma de Gerenciamento de Eventos Acadêmicos

O **EduConnect** é uma plataforma desenvolvida para facilitar o gerenciamento de eventos acadêmicos, permitindo o cadastro de participantes, a organização de eventos e o controle de inscrições.

O projeto foi desenvolvido como parte da avaliação prática da disciplina **Sistemas de Banco de Dados I**, integrando banco de dados MySQL, API REST com FastAPI e uma interface web de gerenciamento.

---

## Objetivo do Projeto

Desenvolver uma solução integrada para organizar eventos acadêmicos, controlar vagas, gerenciar participantes e garantir a integridade das inscrições.

## Funcionalidades

### Gestão de participantes
- Cadastro de participantes.
- Consulta de participantes.
- Identificação por e-mail único.
- Consulta do histórico de inscrições.

### Gestão de eventos
- Cadastro e consulta de eventos.
- Controle da capacidade máxima.
- Gerenciamento da situação dos eventos.
- Abertura de eventos planejados.

### Gestão de inscrições
- Realização de inscrições.
- Confirmação e cancelamento.
- Controle de vagas disponíveis.
- Prevenção de inscrições duplicadas.
- Preservação do histórico de cancelamentos.

### Relatórios
- Consulta da capacidade dos eventos.
- Identificação de eventos sem inscrições.
- Identificação de participantes inscritos em múltiplos eventos.
- Identificação de eventos com capacidade esgotada.

### Painel de gerenciamento
- Interface visual com identidade premium navy.
- Indicadores conectados aos dados reais da API.
- Listagem dinâmica dos próximos eventos.
- Resumo da situação dos eventos.

---

## Regras de Negócio

O sistema implementa as seguintes regras:

1. Somente eventos com situação ABERTO aceitam inscrições.
2. Um participante não pode possuir duas inscrições confirmadas para o mesmo evento.
3. O número de inscrições confirmadas não pode ultrapassar a capacidade máxima.
4. O cancelamento de uma inscrição libera a respectiva vaga.
5. O histórico de inscrições canceladas é preservado.
6. O controle transacional protege a capacidade do evento em operações simultâneas.

---

## Tecnologias Utilizadas

| Tecnologia | Aplicação |
|---|---|
| Python | Linguagem de programação |
| FastAPI | Desenvolvimento da API REST |
| MySQL 8.0 | Banco de dados relacional no Docker |
| MySQL Connector | Conexão entre Python e MySQL |
| HTML5 | Estrutura da interface |
| CSS3 | Estilização e responsividade |
| JavaScript | Interatividade e integração com a API |
| Docker | Containerização da aplicação |
| Docker Compose | Orquestração dos serviços |
| Git e GitHub | Controle de versão |

---

## Arquitetura da Aplicação

O EduConnect possui três componentes principais:

- **Frontend:** interface web desenvolvida com HTML, CSS e JavaScript.
- **Backend:** API REST desenvolvida com FastAPI e Python.
- **Banco de dados:** MySQL, responsável pela persistência e integridade das informações.

A comunicação entre a interface, a API e o banco de dados permite centralizar as operações e manter os dados consistentes.

---

## Estrutura do Projeto

```text
EDUCONNECT/
│
├── app/
│   ├── routers/
│   ├── schemas/
│   ├── services/
│   ├── database.py
│   └── main.py
│
├── frontend/
│   ├── css/
│   │   └── style.css
│   ├── js/
│   │   └── app.js
│   └── index.html
│
├── script_educonnect.sql
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .dockerignore
└── .gitignore
```

---

## Como Executar o Projeto

### Pré-requisitos

- Docker Desktop instalado e em execução.
- Git instalado.
- PowerShell ou terminal compatível.

### 1. Configurar as variáveis de ambiente

Criar o arquivo `.env` na pasta principal, utilizando as variáveis esperadas pelo projeto:

```env
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=educonnect_app
DB_PASSWORD=sua_senha
DB_NAME=educonnect
MYSQL_ROOT_PASSWORD=sua_senha_root
```

Utilize suas próprias senhas. Não publique o arquivo `.env` no GitHub.

### 2. Iniciar a aplicação

Na pasta do projeto, execute:

```powershell
docker compose up --build -d
```

### 3. Verificar os serviços

```powershell
docker compose ps
```

### 4. Acessar o sistema

**Painel EduConnect:**

http://127.0.0.1:8000/painel

**Documentação interativa da API:**

http://127.0.0.1:8000/docs

---

## Endpoints da API

| Recurso | Operações disponíveis |
|---|---|
| Participantes | GET e POST |
| Eventos | GET, POST e PATCH |
| Inscrições | POST e PATCH para cancelamento |
| Relatórios | Consultas analíticas por GET |

A documentação completa dos endpoints está disponível no Swagger da aplicação.

---

## Banco de Dados

O banco de dados é estruturado em três entidades principais:

- **participante:** armazena os dados dos participantes.
- **evento:** armazena as informações e a capacidade dos eventos.
- **inscricao:** registra as inscrições e suas respectivas situações.

Foram implementadas chaves primárias, chaves estrangeiras, restrições de integridade, índices e controle de unicidade para inscrições confirmadas.

O script `script_educonnect.sql` contém a estrutura de criação do banco, as tabelas, as restrições e os dados iniciais de demonstração.

---

## Status do Desenvolvimento

O projeto já possui:

- Modelagem conceitual e relacional.
- Banco de dados MySQL estruturado.
- API REST integrada ao banco de dados.
- Regras de negócio e controle transacional.
- Relatórios e consultas analíticas.
- Teste de concorrência de inscrições.
- Containerização com Docker Compose.
- Interface web premium navy.
- Painel integrado aos dados reais da API.

**Em desenvolvimento:** expansão das telas e funcionalidades dos módulos de gerenciamento.

---

## Projeto Acadêmico

**Disciplina:** Sistemas de Banco de Dados I

**Projeto:** EduConnect — Gerenciamento de Eventos Acadêmicos

**Tecnologias centrais:** Python, FastAPI, MySQL e Docker.

---
