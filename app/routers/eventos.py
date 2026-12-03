from fastapi import APIRouter, HTTPException

from app.database import conectar_banco
from app.schemas.evento import EventoEntrada


router = APIRouter(
    prefix="/eventos",
    tags=["Eventos"]
)


def _validar_id(valor: int, nome: str):
    if valor <= 0:
        raise HTTPException(
            status_code=400,
            detail=f"O identificador do {nome} deve ser positivo."
        )


# Consultar todos os eventos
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

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao consultar eventos."
        )

    finally:
        if cursor is not None:
            cursor.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


# Consultar eventos disponiveis: ABERTOS e com ao menos uma vaga
@router.get("/disponiveis")
def listar_eventos_disponiveis():

    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()
        cursor = conexao.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                e.id_evento,
                e.titulo,
                e.data_inicio,
                e.data_fim,
                e.capacidade_maxima,
                COUNT(i.id_inscricao) AS total_confirmados,
                e.capacidade_maxima - COUNT(i.id_inscricao)
                    AS vagas_restantes
            FROM evento AS e
            LEFT JOIN inscricao AS i
                ON e.id_evento = i.id_evento
                AND i.situacao = 'CONFIRMADA'
            WHERE e.situacao = 'ABERTO'
            GROUP BY
                e.id_evento,
                e.titulo,
                e.data_inicio,
                e.data_fim,
                e.capacidade_maxima
            HAVING e.capacidade_maxima - COUNT(i.id_inscricao) > 0
            ORDER BY e.data_inicio
        """)

        resultados = cursor.fetchall()

        return {
            "total_eventos_disponiveis": len(resultados),
            "eventos": resultados
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao consultar eventos disponiveis."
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
        # Verifica se a data final nao e anterior a data inicial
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
            "id_evento": cursor.lastrowid,
            "situacao": evento.situacao
        }

    except HTTPException:
        raise

    except Exception:
        if conexao is not None:
            conexao.rollback()

        raise HTTPException(
            status_code=500,
            detail="Erro interno ao cadastrar evento."
        )

    finally:
        if cursor is not None:
            cursor.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


# Transicao de situacao de um evento, de forma atomica.
# A linha do evento e bloqueada (FOR UPDATE) para que a leitura da
# situacao atual e a alteracao aconteçam sem interferencia de outra
# requisicao (por exemplo, uma inscricao simultanea).
def _alterar_situacao(id_evento, situacoes_permitidas, nova_situacao,
                      mensagem_sucesso, mensagem_conflito):

    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()
        cursor = conexao.cursor(dictionary=True)

        cursor.execute("""
            SELECT id_evento, situacao
            FROM evento
            WHERE id_evento = %s
            FOR UPDATE
        """, (id_evento,))

        evento = cursor.fetchone()

        if evento is None:
            raise HTTPException(
                status_code=404,
                detail="Evento não encontrado."
            )

        if evento["situacao"] not in situacoes_permitidas:
            raise HTTPException(
                status_code=409,
                detail=mensagem_conflito
            )

        cursor.execute("""
            UPDATE evento
            SET situacao = %s
            WHERE id_evento = %s
        """, (nova_situacao, id_evento))

        conexao.commit()

        return {
            "mensagem": mensagem_sucesso,
            "id_evento": id_evento,
            "situacao": nova_situacao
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
            detail="Erro interno ao alterar a situação do evento."
        )

    finally:
        if cursor is not None:
            cursor.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


# Abrir evento para inscricoes (PLANEJADO -> ABERTO)
@router.patch("/{id_evento}/abrir")
def abrir_evento(id_evento: int):

    _validar_id(id_evento, "evento")

    return _alterar_situacao(
        id_evento,
        ("PLANEJADO",),
        "ABERTO",
        "Evento aberto para inscrições!",
        "Somente eventos planejados podem ser abertos."
    )


# Encerrar evento (ABERTO -> ENCERRADO). Inscricoes confirmadas
# sao mantidas como historico da participacao.
@router.patch("/{id_evento}/encerrar")
def encerrar_evento(id_evento: int):

    _validar_id(id_evento, "evento")

    return _alterar_situacao(
        id_evento,
        ("ABERTO",),
        "ENCERRADO",
        "Evento encerrado.",
        "Somente eventos abertos podem ser encerrados."
    )


# Cancelar evento (PLANEJADO ou ABERTO -> CANCELADO). Deixa de aceitar
# novas inscricoes; as inscricoes existentes permanecem registradas.
@router.patch("/{id_evento}/cancelar")
def cancelar_evento(id_evento: int):

    _validar_id(id_evento, "evento")

    return _alterar_situacao(
        id_evento,
        ("PLANEJADO", "ABERTO"),
        "CANCELADO",
        "Evento cancelado.",
        "Somente eventos planejados ou abertos podem ser cancelados."
    )


# Consultar participantes de um evento
@router.get("/{id_evento}/participantes")
def listar_participantes_evento(id_evento: int):

    _validar_id(id_evento, "evento")

    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()
        cursor = conexao.cursor(dictionary=True)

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
