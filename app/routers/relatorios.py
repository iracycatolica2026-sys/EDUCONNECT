
from fastapi import APIRouter, HTTPException
from app.database import conectar_banco

router = APIRouter(
    prefix="/relatorios",
    tags=["Relatórios"]
)


# Consultar quantidade de participantes confirmados
# e vagas restantes por evento
@router.get("/eventos/capacidade")
def consultar_capacidade_eventos():

    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()
        cursor = conexao.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                e.id_evento,
                e.titulo,
                e.capacidade_maxima,
                e.situacao,
                COUNT(i.id_inscricao) AS total_confirmados,
                e.capacidade_maxima - COUNT(i.id_inscricao)
                    AS vagas_restantes
            FROM evento AS e
            LEFT JOIN inscricao AS i
                ON e.id_evento = i.id_evento
                AND i.situacao = 'CONFIRMADA'
            GROUP BY
                e.id_evento,
                e.titulo,
                e.capacidade_maxima,
                e.situacao
            ORDER BY e.data_inicio
        """)

        resultados = cursor.fetchall()

        return {
            "total_eventos": len(resultados),
            "eventos": resultados
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro ao consultar capacidade dos eventos."
        )

    finally:
        if cursor is not None:
            cursor.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()

# Consultar eventos sem nenhuma inscrição
@router.get("/eventos/sem-inscricoes")
def consultar_eventos_sem_inscricoes():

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
                e.situacao
            FROM evento AS e
            LEFT JOIN inscricao AS i
                ON e.id_evento = i.id_evento
            WHERE i.id_inscricao IS NULL
            ORDER BY e.data_inicio
        """)

        resultados = cursor.fetchall()

        return {
            "total_eventos_sem_inscricoes": len(resultados),
            "eventos": resultados
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro ao consultar eventos sem inscrições."
        )

    finally:
        if cursor is not None:
            cursor.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()


# Consultar participantes inscritos em mais de um evento
@router.get("/participantes/multiplos-eventos")
def consultar_participantes_multiplos_eventos():

    conexao = None
    cursor = None

    try:
        conexao = conectar_banco()
        cursor = conexao.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                p.id_participante,
                p.nome,
                p.email,
                COUNT(DISTINCT i.id_evento) AS total_eventos
            FROM participante AS p
            INNER JOIN inscricao AS i
                ON p.id_participante = i.id_participante
            WHERE i.situacao = 'CONFIRMADA'
            GROUP BY
                p.id_participante,
                p.nome,
                p.email
            HAVING COUNT(DISTINCT i.id_evento) > 1
            ORDER BY total_eventos DESC, p.nome
        """)

        resultados = cursor.fetchall()

        return {
            "total_participantes": len(resultados),
            "participantes": resultados
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro ao consultar participantes em múltiplos eventos."
        )

    finally:
        if cursor is not None:
            cursor.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()

# Consultar eventos que atingiram a capacidade máxima
@router.get("/eventos/capacidade-esgotada")
def consultar_eventos_capacidade_esgotada():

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
                COUNT(i.id_inscricao) AS total_confirmados
            FROM evento AS e
            INNER JOIN inscricao AS i
                ON e.id_evento = i.id_evento
                AND i.situacao = 'CONFIRMADA'
            GROUP BY
                e.id_evento,
                e.titulo,
                e.data_inicio,
                e.data_fim,
                e.capacidade_maxima
            HAVING COUNT(i.id_inscricao) >= e.capacidade_maxima
            ORDER BY e.data_inicio
        """)

        resultados = cursor.fetchall()

        return {
            "total_eventos": len(resultados),
            "eventos": resultados
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro ao consultar eventos com capacidade esgotada."
        )

    finally:
        if cursor is not None:
            cursor.close()

        if conexao is not None and conexao.is_connected():
            conexao.close()
