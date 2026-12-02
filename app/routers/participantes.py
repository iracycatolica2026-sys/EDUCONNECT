
from fastapi import APIRouter, HTTPException
from mysql.connector import IntegrityError

from app.database import conectar_banco
from app.schemas.participante import ParticipanteEntrada


router = APIRouter(
    prefix="/participantes",
    tags=["Participantes"]
)


# Consultar participantes
@router.get("/")
def listar_participantes():

    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()
        cursor = conexao.cursor(dictionary=True)

        cursor.execute("""
            SELECT id_participante, nome, email
            FROM participante
            ORDER BY nome
        """)

        return cursor.fetchall()

    except Exception as erro:
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao consultar participantes: {erro}"
        )

    finally:
        if cursor is not None:
            cursor.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


# Cadastrar participante
@router.post("/", status_code=201)
def cadastrar_participante(participante: ParticipanteEntrada):

    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()
        cursor = conexao.cursor()

        cursor.execute("""
            INSERT INTO participante (nome, email)
            VALUES (%s, %s)
        """, (
            participante.nome.strip(),
            participante.email
        ))

        conexao.commit()

        return {
            "mensagem": "Participante cadastrado com sucesso!",
            "id_participante": cursor.lastrowid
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

# Consultar inscrições de um participante
@router.get("/{id_participante}/inscricoes")
def consultar_inscricoes_participante(id_participante: int):

    if id_participante <= 0:
        raise HTTPException(
            status_code=400,
            detail="O identificador do participante deve ser positivo."
        )

    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()
        cursor = conexao.cursor(dictionary=True)

        # 1. Verificar se o participante existe
        cursor.execute("""
            SELECT id_participante, nome, email
            FROM participante
            WHERE id_participante = %s
        """, (id_participante,))

        participante = cursor.fetchone()

        if participante is None:
            raise HTTPException(
                status_code=404,
                detail="Participante não encontrado."
            )

        # 2. Consultar as inscrições e os respectivos eventos
        cursor.execute("""
            SELECT
                i.id_inscricao,
                i.situacao AS situacao_inscricao,
                e.id_evento,
                e.titulo AS nome_evento,
                e.data_inicio,
                e.data_fim,
                e.situacao AS situacao_evento
            FROM inscricao AS i
            INNER JOIN evento AS e
                ON i.id_evento = e.id_evento
            WHERE i.id_participante = %s
            ORDER BY e.data_inicio
        """, (id_participante,))

        inscricoes = cursor.fetchall()

        return {
            "participante": participante,
            "total_inscricoes": len(inscricoes),
            "inscricoes": inscricoes
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao consultar inscrições."
        )

    finally:
        if cursor is not None:
            cursor.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()
