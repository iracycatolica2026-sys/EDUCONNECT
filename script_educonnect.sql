-- ==========================================================
-- PROJETO: EDUCONNECT
-- SCRIPT DE CRIACAO E INICIALIZACAO DO BANCO DE DADOS
-- ==========================================================

-- 1. CRIACAO DO BANCO

CREATE DATABASE IF NOT EXISTS educonnect
DEFAULT CHARACTER SET utf8mb4
COLLATE utf8mb4_general_ci;

USE educonnect;


-- ==========================================================
-- 2. TABELA PARTICIPANTE
-- ==========================================================

CREATE TABLE participante (
    id_participante BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    nome VARCHAR(180) NOT NULL,
    email VARCHAR(254) NOT NULL,

    CONSTRAINT pk_participante
        PRIMARY KEY (id_participante),

    CONSTRAINT uq_participante_email
        UNIQUE (email)

) ENGINE=InnoDB
DEFAULT CHARSET=utf8mb4
COLLATE=utf8mb4_general_ci;


-- ==========================================================
-- 3. TABELA EVENTO
-- ==========================================================

CREATE TABLE evento (
    id_evento BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    titulo VARCHAR(180) NOT NULL,
    data_inicio DATETIME NOT NULL,
    data_fim DATETIME NOT NULL,
    capacidade_maxima INT UNSIGNED NOT NULL,
    situacao VARCHAR(20) NOT NULL,

    CONSTRAINT pk_evento
        PRIMARY KEY (id_evento),

    CONSTRAINT chk_evento_capacidade
        CHECK (capacidade_maxima > 0),

    CONSTRAINT chk_evento_periodo
        CHECK (data_fim >= data_inicio),

    CONSTRAINT chk_evento_situacao
        CHECK (
            situacao IN (
                'PLANEJADO',
                'ABERTO',
                'ENCERRADO',
                'CANCELADO'
            )
        )

) ENGINE=InnoDB
DEFAULT CHARSET=utf8mb4
COLLATE=utf8mb4_general_ci;


-- ==========================================================
-- 4. TABELA INSCRICAO
-- ==========================================================

CREATE TABLE inscricao (
    id_inscricao BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    id_participante BIGINT UNSIGNED NOT NULL,
    id_evento BIGINT UNSIGNED NOT NULL,
    situacao VARCHAR(20) NOT NULL,

    id_evento_ativo BIGINT UNSIGNED
        GENERATED ALWAYS AS (
            CASE
                WHEN situacao = 'CONFIRMADA'
                THEN id_evento
                ELSE NULL
            END
        ) STORED,

    CONSTRAINT pk_inscricao
        PRIMARY KEY (id_inscricao),

    CONSTRAINT uq_inscricao_ativa
        UNIQUE (id_participante, id_evento_ativo),

    CONSTRAINT chk_inscricao_situacao
        CHECK (
            situacao IN ('CONFIRMADA', 'CANCELADA')
        ),

    CONSTRAINT fk_inscricao_evento
        FOREIGN KEY (id_evento)
        REFERENCES evento (id_evento)
        ON DELETE RESTRICT
        ON UPDATE RESTRICT,

    CONSTRAINT fk_inscricao_participante
        FOREIGN KEY (id_participante)
        REFERENCES participante (id_participante)
        ON DELETE RESTRICT
        ON UPDATE RESTRICT,

    INDEX idx_inscricao_evento_situacao
        (id_evento, situacao),

    INDEX idx_inscricao_participante
        (id_participante)

) ENGINE=InnoDB
DEFAULT CHARSET=utf8mb4
COLLATE=utf8mb4_general_ci;


-- ==========================================================
-- 5. DADOS INICIAIS - PARTICIPANTES
-- ==========================================================

INSERT INTO participante
    (id_participante, nome, email)
VALUES
    (101, 'Marina Lopes', 'marina@gmail.com'),
    (102, 'Rafael Nunes', 'rafael@gmail.com'),
    (103, 'Sofia Prado', 'sofia@gmail.com');


-- ==========================================================
-- 6. DADOS INICIAIS - EVENTOS
-- ==========================================================

INSERT INTO evento
    (id_evento, titulo, data_inicio, data_fim,
     capacidade_maxima, situacao)
VALUES
    (1, 'Treinamento IA',
     '2027-02-12 08:00:00', '2027-02-22 18:00:00',
     60, 'ABERTO'),

    (2, 'Treinamento Banco de dados',
     '2027-03-12 08:00:00', '2027-03-22 18:00:00',
     60, 'ABERTO'),

    (3, 'Treinamento Engenharia de Software',
     '2027-04-12 08:00:00', '2027-04-22 18:00:00',
     60, 'ABERTO'),

    -- Evento com UMA vaga: serve para demonstrar a regra da ultima vaga
    (4, 'Workshop Ultima Vaga',
     '2027-05-10 09:00:00', '2027-05-10 17:00:00',
     1, 'ABERTO'),

    -- Evento PLANEJADO: serve para demonstrar PATCH /eventos/5/abrir
    (5, 'Palestra de Seguranca da Informacao',
     '2027-06-15 19:00:00', '2027-06-15 21:00:00',
     40, 'PLANEJADO');


-- ==========================================================
-- 7. DADOS INICIAIS - INSCRICOES
-- ==========================================================

INSERT INTO inscricao
    (id_participante, id_evento, situacao)
VALUES
    (101, 1, 'CONFIRMADA'),
    (102, 2, 'CONFIRMADA'),
    (103, 3, 'CONFIRMADA');


-- ==========================================================
-- 8. CONSULTAS SQL PARA DEMONSTRACAO
-- ==========================================================

-- 8.1 Listar eventos abertos

SELECT
    id_evento,
    titulo,
    capacidade_maxima
FROM evento
WHERE situacao = 'ABERTO'
ORDER BY titulo;


-- 8.2 Consultar participantes e respectivos eventos

SELECT
    p.nome AS Participante,
    p.email AS Email,
    e.titulo AS Evento,
    e.data_inicio AS Inicio,
    i.situacao AS Situacao_Inscricao
FROM inscricao AS i
INNER JOIN participante AS p
    ON i.id_participante = p.id_participante
INNER JOIN evento AS e
    ON i.id_evento = e.id_evento
ORDER BY p.nome;


-- 8.3 Consultar capacidade e vagas restantes

SELECT
    e.id_evento,
    e.titulo,
    e.capacidade_maxima,
    COUNT(i.id_inscricao) AS vagas_ocupadas,
    e.capacidade_maxima - COUNT(i.id_inscricao)
        AS vagas_disponiveis
FROM evento AS e
LEFT JOIN inscricao AS i
    ON e.id_evento = i.id_evento
    AND i.situacao = 'CONFIRMADA'
GROUP BY
    e.id_evento,
    e.titulo,
    e.capacidade_maxima
ORDER BY e.titulo;


-- 8.4 Eventos sem nenhum registro de inscricao

SELECT
    e.id_evento,
    e.titulo
FROM evento AS e
LEFT JOIN inscricao AS i
    ON e.id_evento = i.id_evento
WHERE i.id_inscricao IS NULL;


-- 8.5 Participantes inscritos em mais de um evento

SELECT
    p.id_participante,
    p.nome,
    COUNT(DISTINCT i.id_evento) AS total_eventos
FROM participante AS p
INNER JOIN inscricao AS i
    ON p.id_participante = i.id_participante
WHERE i.situacao = 'CONFIRMADA'
GROUP BY
    p.id_participante,
    p.nome
HAVING COUNT(DISTINCT i.id_evento) > 1;


-- 8.6 Eventos com capacidade esgotada

SELECT
    e.id_evento,
    e.titulo,
    e.capacidade_maxima,
    COUNT(i.id_inscricao) AS total_confirmadas
FROM evento AS e
INNER JOIN inscricao AS i
    ON e.id_evento = i.id_evento
WHERE i.situacao = 'CONFIRMADA'
GROUP BY
    e.id_evento,
    e.titulo,
    e.capacidade_maxima
HAVING COUNT(i.id_inscricao) >= e.capacidade_maxima;
