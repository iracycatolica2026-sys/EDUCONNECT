"""
Testes de concorrencia das inscricoes do EduConnect.

Cenario 1 - Ultima vaga:
    Evento com 1 vaga e 2 participantes diferentes tentando se inscrever
    ao mesmo tempo. Apenas uma inscricao pode ser CONFIRMADA.

Cenario 2 - Operacao repetida:
    Um unico participante envia a mesma inscricao 5 vezes ao mesmo tempo
    em um evento com varias vagas. Apenas uma inscricao CONFIRMADA pode existir.

Como executar (com os containers no ar):

    docker compose exec api python teste_concorrencia.py
"""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from datetime import datetime, timedelta
from uuid import uuid4

from app.database import conectar_banco
from app.services.inscricao_service import InscricaoService


# =====================================================
# PREPARACAO DOS CENARIOS
# =====================================================

def criar_evento(cursor, titulo, capacidade):

    data_inicio = datetime.now()
    data_fim = data_inicio + timedelta(days=1)

    cursor.execute("""
        INSERT INTO evento (
            titulo,
            data_inicio,
            data_fim,
            capacidade_maxima,
            situacao
        )
        VALUES (%s, %s, %s, %s, 'ABERTO')
    """, (titulo, data_inicio, data_fim, capacidade))

    return cursor.lastrowid


def criar_participantes(cursor, quantidade, identificador):

    ids = []

    for numero in range(1, quantidade + 1):

        cursor.execute("""
            INSERT INTO participante (nome, email)
            VALUES (%s, %s)
        """, (
            f"Participante Teste {numero}",
            f"teste{numero}_{identificador}@educonnect.com"
        ))

        ids.append(cursor.lastrowid)

    return ids


def preparar_cenario(titulo, capacidade, quantidade_participantes):

    conexao = conectar_banco()
    cursor = conexao.cursor()

    try:
        identificador = uuid4().hex[:8]

        id_evento = criar_evento(
            cursor,
            f"{titulo} {identificador}",
            capacidade
        )

        participantes = criar_participantes(
            cursor,
            quantidade_participantes,
            identificador
        )

        conexao.commit()

        return id_evento, participantes

    except Exception:
        conexao.rollback()
        raise

    finally:
        cursor.close()
        conexao.close()


# =====================================================
# EXECUCAO DAS TENTATIVAS SIMULTANEAS
# =====================================================

def tentar_inscricao(id_participante, id_evento, barreira):

    # Todas as tarefas esperam aqui e disparam juntas
    barreira.wait()

    try:
        resultado = InscricaoService.realizar_inscricao(
            id_participante,
            id_evento
        )

        return {
            "resultado": "CONFIRMADA",
            "mensagem": resultado["mensagem"],
            "participante": id_participante
        }

    except ValueError as erro:
        return {
            "resultado": "RECUSADA",
            "mensagem": str(erro),
            "participante": id_participante
        }

    except Exception as erro:
        return {
            "resultado": "ERRO",
            "mensagem": repr(erro),
            "participante": id_participante
        }


def disparar(tentativas, id_evento):
    """tentativas: lista de id_participante (pode repetir o mesmo id)."""

    barreira = Barrier(len(tentativas))

    with ThreadPoolExecutor(max_workers=len(tentativas)) as executor:
        tarefas = [
            executor.submit(tentar_inscricao, id_p, id_evento, barreira)
            for id_p in tentativas
        ]

        return [tarefa.result() for tarefa in tarefas]


def contar_confirmadas(id_evento):

    conexao = conectar_banco()
    cursor = conexao.cursor()

    try:
        cursor.execute("""
            SELECT COUNT(*)
            FROM inscricao
            WHERE id_evento = %s
              AND situacao = 'CONFIRMADA'
        """, (id_evento,))

        return cursor.fetchone()[0]

    finally:
        cursor.close()
        conexao.close()


def imprimir(resultados):

    for resultado in resultados:
        print(
            f"  Participante {resultado['participante']}: "
            f"{resultado['resultado']} - {resultado['mensagem']}"
        )


def sem_erros(resultados):
    return all(
        r["resultado"] in ("CONFIRMADA", "RECUSADA") for r in resultados
    )


# =====================================================
# CENARIOS
# =====================================================

def cenario_ultima_vaga():

    print("\n[1] ULTIMA VAGA: 2 participantes diferentes, 1 vaga")

    id_evento, participantes = preparar_cenario(
        "Teste Ultima Vaga", capacidade=1, quantidade_participantes=2
    )

    resultados = disparar(participantes, id_evento)
    imprimir(resultados)

    confirmadas = contar_confirmadas(id_evento)
    print(f"  Confirmadas no banco: {confirmadas} (esperado: 1)")

    return confirmadas == 1 and sem_erros(resultados)


def cenario_operacao_repetida():

    print("\n[2] OPERACAO REPETIDA: mesmo participante, 5 requisicoes")

    id_evento, participantes = preparar_cenario(
        "Teste Repeticao", capacidade=10, quantidade_participantes=1
    )

    resultados = disparar(participantes * 5, id_evento)
    imprimir(resultados)

    confirmadas = contar_confirmadas(id_evento)
    print(f"  Confirmadas no banco: {confirmadas} (esperado: 1)")

    return confirmadas == 1 and sem_erros(resultados)


if __name__ == "__main__":

    print("INICIANDO TESTES DE CONCORRENCIA...")

    aprovados = [
        cenario_ultima_vaga(),
        cenario_operacao_repetida()
    ]

    print()

    if all(aprovados):
        print("SUCESSO: o controle de concorrencia funcionou nos 2 cenarios.")
    else:
        print("ATENCAO: algum cenario nao teve o resultado esperado.")
        raise SystemExit(1)
