
from pydantic import BaseModel, EmailStr, Field
from mysql.connector import IntegrityError
from fastapi import FastAPI, HTTPException
from app.database import conectar_banco

# Criando a aplicação FastAPI
app = FastAPI(
    title="EduConnect API",
    description="API para gerenciamento de eventos acadêmicos",
    version="1.0.0"
)

# Modelo de dados para cadastro de participantes
class ParticipanteEntrada(BaseModel):

    nome: str = Field(min_length=3, max_length=180)
    email: EmailStr

# Rota inicial
@app.get("/")
def inicio():
    return {
        "mensagem": "API EduConnect funcionando!"
    }


# Consultar participantes cadastrados
@app.get("/participantes")
def listar_participantes():

    conexao = None
    cursor = None

    try:
        # Estabelece conexão com o MySQL
        conexao = conectar_banco()

        # Cria cursor para executar comandos SQL
        cursor = conexao.cursor(dictionary=True)

        # Consulta os participantes
        cursor.execute("""
            SELECT
                id_participante,
                nome,
                email
            FROM participante
            ORDER BY nome
        """)

        # Recupera os registros
        participantes = cursor.fetchall()

        return participantes

    except Exception as erro:
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao consultar participantes: {erro}"
        )

    finally:
        # Fecha o cursor e a conexão
        if cursor is not None:
            cursor.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


# Consultar eventos cadastrados
@app.get("/eventos")
def listar_eventos():

    conexao = None
    cursor = None

    try:
        # Estabelece conexão com o MySQL
        conexao = conectar_banco()

        # Cria cursor para executar comandos SQL
        cursor = conexao.cursor(dictionary=True)

        # Consulta os eventos
        cursor.execute("""
            SELECT
                id_evento,
                titulo,
                data_inicio,
                data_fim,
                capacidade_maxima,
                situacao
            FROM evento
            ORDER BY data_inicio
        """)

        # Recupera os registros
        eventos = cursor.fetchall()

        return eventos

    except Exception as erro:
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao consultar eventos: {erro}"
        )

    finally:
        if cursor is not None:
            cursor.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()

# Consultar inscrições com dados dos participantes e eventos
@app.get("/inscricoes")
def listar_inscricoes():

    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()

        cursor = conexao.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                i.id_inscricao,
                p.id_participante,
                p.nome AS participante,
                p.email,
                e.id_evento,
                e.titulo AS evento,
                e.data_inicio,
                i.situacao AS situacao_inscricao
            FROM inscricao AS i
            INNER JOIN participante AS p
                ON i.id_participante = p.id_participante
            INNER JOIN evento AS e
                ON i.id_evento = e.id_evento
            ORDER BY i.id_inscricao
        """)

        inscricoes = cursor.fetchall()

        return inscricoes

    except Exception as erro:
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao consultar inscrições: {erro}"
        )

    finally:
        if cursor is not None:
            cursor.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


# Cadastrar novo participante
@app.post("/participantes", status_code=201)
def cadastrar_participante(participante: ParticipanteEntrada):

    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()
        cursor = conexao.cursor()

        # Insere o participante no banco
        cursor.execute("""
            INSERT INTO participante (nome, email)
            VALUES (%s, %s)
        """, (
            participante.nome.strip(),
            participante.email
        ))

        # Confirma a gravação
        conexao.commit()

        # Recupera o ID gerado pelo MySQL
        novo_id = cursor.lastrowid

        return {
            "mensagem": "Participante cadastrado com sucesso!",
            "id_participante": novo_id
        }

    except IntegrityError:
        if conexao is not None:
            conexao.rollback()

        raise HTTPException(
            status_code=409,
            detail="Este e-mail já está cadastrado."
        )

    except Exception as erro:
        if conexao is not None:
            conexao.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Erro ao cadastrar participante: {erro}"
        )

    finally:
        if cursor is not None:
            cursor.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()
