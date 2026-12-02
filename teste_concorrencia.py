
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from datetime import datetime, timedelta
from uuid import uuid4

from app.database import conectar_banco
from app.services.inscricao_service import InscricaoService


# =====================================================
# 1. PREPARAR O CENÁRIO DE TESTE
# =====================================================

def preparar_cenario():

    conexao = conectar_banco()
    cursor = conexao.cursor()

    try:
        identificador = uuid4().hex[:8]

        # Criar evento com apenas uma vaga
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
            VALUES (%s, %s, %s, %s, %s)
        """, (
            f"Teste Concorrencia {identificador}",
            data_inicio,
            data_fim,
            1,
            "ABERTO"
        ))

        id_evento = cursor.lastrowid

        # Criar dois participantes diferentes
        participantes = []

        for numero in range(1, 3):

            cursor.execute("""
                INSERT INTO participante (nome, email)
                VALUES (%s, %s)
            """, (
                f"Participante Teste {numero}",
                f"teste{numero}_{identificador}@educonnect.com"
            ))

            participantes.append(cursor.lastrowid)

        conexao.commit()

        return id_evento, participantes

    except Exception:
        conexao.rollback()
        raise

    finally:
        cursor.close()
        conexao.close()


# =====================================================
# 2. SIMULAR AS DUAS TENTATIVAS SIMULTÂNEAS
# =====================================================

def tentar_inscricao(id_participante, id_evento, barreira):

    # Aguarda as duas tarefas estarem prontas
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


# =====================================================
# 3. EXECUTAR O TESTE
# =====================================================

if __name__ == "__main__":

    print("\nINICIANDO TESTE DE CONCORRÊNCIA...\n")

    id_evento, participantes = preparar_cenario()

    print("Evento criado:", id_evento)
    print("Capacidade: 1 vaga")
    print("Participantes:", participantes)

    barreira = Barrier(2)

    with ThreadPoolExecutor(max_workers=2) as executor:

        tarefas = []

        for id_participante in participantes:

            tarefa = executor.submit(
                tentar_inscricao,
                id_participante,
                id_evento,
                barreira
            )

            tarefas.append(tarefa)

        resultados = [tarefa.result() for tarefa in tarefas]

    print("\nRESULTADOS DAS TENTATIVAS:\n")

    for resultado in resultados:

        print("Participante:", resultado["participante"])
        print("Resultado:", resultado["resultado"])
        print("Mensagem:", resultado["mensagem"])
        print("-" * 45)

    # =================================================
    # 4. CONFERIR O RESULTADO DIRETAMENTE NO BANCO
    # =================================================

    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute("""
        SELECT COUNT(*)
        FROM inscricao
        WHERE id_evento = %s
          AND situacao = 'CONFIRMADA'
    """, (id_evento,))

    total_confirmadas = cursor.fetchone()[0]

    cursor.close()
    conexao.close()

    print("\nVERIFICAÇÃO FINAL:")
    print("Inscrições confirmadas:", total_confirmadas)
    print("Capacidade do evento: 1")

    if total_confirmadas == 1 and all(
        resultado["resultado"] in ("CONFIRMADA", "RECUSADA")
        for resultado in resultados
    ):
        print("\nSUCESSO: O controle de concorrência funcionou!")

    else:
        print("\nATENÇÃO: O resultado não foi o esperado.")
