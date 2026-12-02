
from fastapi import APIRouter, HTTPException

from app.database import conectar_banco
from app.schemas.evento import EventoEntrada


router = APIRouter(
    prefix="/eventos",
    tags=["Eventos"]
)


# Consultar eventos
@router.get("/")
def listar_eventos():

    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()
        cursor = conexao.cursor(dictionary=True)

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

        return cursor.fetchall()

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


# Cadastrar evento
@router.post("/", status_code=201)
def cadastrar_evento(evento: EventoEntrada):

    conexao = None
    cursor = None

    try:
        # Verifica se a data final é posterior à data inicial
        if evento.data_fim < evento.data_inicio:
            raise HTTPException(
                status_code=400,
                detail="A data final não pode ser anterior à data inicial."
            )

        conexao = conectar_banco()
        cursor = conexao.cursor()

        cursor.execute("""
            INSERT INTO evento (
                titulo,
                data_inicio,
                data_fim,
                capacidade_maxima,
                situacao
            )
            VALUES (%s, %s, %s, %s, %s)
        """, (
            evento.titulo.strip(),
            evento.data_inicio,
            evento.data_fim,
            evento.capacidade_maxima,
            evento.situacao
        ))

        conexao.commit()

        return {
            "mensagem": "Evento cadastrado com sucesso!",
            "id_evento": cursor.lastrowid
        }

    except HTTPException:
        raise

    except Exception as erro:
        if conexao is not None:
            conexao.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Erro ao cadastrar evento: {erro}"
        )

    finally:
        if cursor is not None:
            cursor.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()

# Abrir evento para inscrições
@router.patch("/{id_evento}/abrir")
def abrir_evento(id_evento: int):

    if id_evento <= 0:
        raise HTTPException(
            status_code=400,
            detail="O identificador do evento deve ser positivo."
        )

    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()
        cursor = conexao.cursor(dictionary=True)

        # 1. Consultar e bloquear o evento
        cursor.execute("""
            SELECT id_evento, situacao
            FROM evento
            WHERE id_evento = %s
            FOR UPDATE
        """, (id_evento,))

        evento = cursor.fetchone()

        # 2. Verificar se o evento existe
        if evento is None:
            raise HTTPException(
                status_code=404,
                detail="Evento não encontrado."
            )

        # 3. Verificar a situação atual
        if evento["situacao"] != "PLANEJADO":
            raise HTTPException(
                status_code=409,
                detail="Somente eventos planejados podem ser abertos."
            )

        # 4. Alterar a situação
        cursor.execute("""
            UPDATE evento
            SET situacao = 'ABERTO'
            WHERE id_evento = %s
        """, (id_evento,))

        # 5. Confirmar a transação
        conexao.commit()

        return {
            "mensagem": "Evento aberto para inscrições!",
            "id_evento": id_evento,
            "situacao": "ABERTO"
        }

    except HTTPException:
        if conexao is not None:
            conexao.rollback()
        raise

    except Exception:
        if conexao is not None:
            conexao.rollback()

        raise HTTPException(
            status_code=500,
            detail="Erro interno ao abrir evento."
        )

    finally:
        if cursor is not None:
            cursor.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()

# Consultar participantes de um evento
@router.get("/{id_evento}/participantes")
def listar_participantes_evento(id_evento: int):

    if id_evento <= 0:
        raise HTTPException(
            status_code=400,
            detail="O identificador do evento deve ser positivo."
        )

    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()
        cursor = conexao.cursor(dictionary=True)

        # 1. Verificar se o evento existe
        cursor.execute("""
            SELECT id_evento, titulo, situacao
            FROM evento
            WHERE id_evento = %s
        """, (id_evento,))

        evento = cursor.fetchone()

        if evento is None:
            raise HTTPException(
                status_code=404,
                detail="Evento não encontrado."
            )

        # 2. Consultar os participantes inscritos
        cursor.execute("""
            SELECT
                i.id_inscricao,
                i.situacao AS situacao_inscricao,
                p.id_participante,
                p.nome,
                p.email
            FROM inscricao AS i
            INNER JOIN participante AS p
                ON i.id_participante = p.id_participante
            WHERE i.id_evento = %s
            ORDER BY p.nome
        """, (id_evento,))

        participantes = cursor.fetchall()

        return {
            "evento": evento,
            "total_inscricoes": len(participantes),
            "participantes": participantes
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao consultar participantes do evento."
        )

    finally:
        if cursor is not None:
            cursor.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()
