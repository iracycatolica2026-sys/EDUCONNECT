
from mysql.connector import IntegrityError

from app.database import conectar_banco


# Serviço responsável pelas regras de negócio das inscrições
class InscricaoService:

    @staticmethod
    def realizar_inscricao(id_participante, id_evento):

        conexao = None
        cursor = None

        try:
            conexao = conectar_banco()
            cursor = conexao.cursor(dictionary=True)

            # 1. Bloqueia o evento durante a operação
            cursor.execute("""
                SELECT id_evento, capacidade_maxima, situacao
                FROM evento
                WHERE id_evento = %s
                FOR UPDATE
            """, (id_evento,))

            evento = cursor.fetchone()

            if evento is None:
                raise LookupError("Evento não encontrado.")

            # 2. Verifica se o evento está aberto
            if evento["situacao"] != "ABERTO":
                raise ValueError(
                    "Este evento não está aberto para inscrições."
                )

            # 3. Verifica se o participante existe
            cursor.execute("""
                SELECT id_participante
                FROM participante
                WHERE id_participante = %s
            """, (id_participante,))

            participante = cursor.fetchone()

            if participante is None:
                raise LookupError("Participante não encontrado.")

            # 4. Verifica se já existe inscrição confirmada
            cursor.execute("""
                SELECT id_inscricao
                FROM inscricao
                WHERE id_participante = %s
                  AND id_evento = %s
                  AND situacao = 'CONFIRMADA'
            """, (id_participante, id_evento))

            inscricao_existente = cursor.fetchone()

            if inscricao_existente is not None:
                raise ValueError(
                    "Este participante já possui inscrição confirmada."
                )

            # 5. Conta as inscrições confirmadas
            cursor.execute("""
                SELECT COUNT(*) AS total
                FROM inscricao
                WHERE id_evento = %s
                  AND situacao = 'CONFIRMADA'
            """, (id_evento,))

            resultado = cursor.fetchone()
            total_inscricoes = resultado["total"]

            # 6. Verifica se ainda existem vagas
            if total_inscricoes >= evento["capacidade_maxima"]:
                raise ValueError(
                    "Não há vagas disponíveis para este evento."
                )

            # 7. Confirma a inscrição
            cursor.execute("""
                INSERT INTO inscricao (
                    id_participante,
                    id_evento,
                    situacao
                )
                VALUES (%s, %s, 'CONFIRMADA')
            """, (id_participante, id_evento))

            id_inscricao = cursor.lastrowid

            # 8. Confirma a transação
            conexao.commit()

            return {
                "mensagem": "Inscrição realizada com sucesso!",
                "id_inscricao": id_inscricao,
                "id_participante": id_participante,
                "id_evento": id_evento,
                "situacao": "CONFIRMADA"
            }

        except IntegrityError:
            # Rede de seguranca: se o UNIQUE do banco barrar uma
            # inscricao confirmada duplicada, a resposta e um conflito
            # tratado (409) e nao um erro interno.
            if conexao is not None:
                conexao.rollback()

            raise ValueError(
                "Este participante já possui inscrição confirmada."
            )

        except Exception:
            if conexao is not None:
                conexao.rollback()

            raise

        finally:
            if cursor is not None:
                cursor.close()

            if conexao is not None and conexao.is_connected():
                conexao.close()


    @staticmethod
    def cancelar_inscricao(id_inscricao):

        conexao = None
        cursor = None

        try:
            conexao = conectar_banco()
            cursor = conexao.cursor(dictionary=True)

            # 1. Localiza o evento relacionado à inscrição
            cursor.execute("""
                SELECT id_evento
                FROM inscricao
                WHERE id_inscricao = %s
            """, (id_inscricao,))

            inscricao = cursor.fetchone()

            if inscricao is None:
                raise LookupError("Inscrição não encontrada.")

            id_evento = inscricao["id_evento"]

            # 2. Bloqueia o evento durante o cancelamento
            cursor.execute("""
                SELECT id_evento
                FROM evento
                WHERE id_evento = %s
                FOR UPDATE
            """, (id_evento,))

            # Lê o resultado da consulta e mantém o bloqueio
            evento = cursor.fetchone()

            # 3. Bloqueia e consulta novamente a inscrição
            cursor.execute("""
                SELECT id_inscricao, situacao
                FROM inscricao
                WHERE id_inscricao = %s
                FOR UPDATE
            """, (id_inscricao,))

            inscricao = cursor.fetchone()

            if inscricao["situacao"] == "CANCELADA":
                raise ValueError(
                    "Esta inscrição já está cancelada."
                )

            # 4. Atualiza a situação sem excluir o registro
            cursor.execute("""
                UPDATE inscricao
                SET situacao = 'CANCELADA'
                WHERE id_inscricao = %s
            """, (id_inscricao,))

            # 5. Confirma a transação
            conexao.commit()

            return {
                "mensagem": "Inscrição cancelada com sucesso!",
                "id_inscricao": id_inscricao,
                "situacao": "CANCELADA"
            }

        except Exception:
            if conexao is not None:
                conexao.rollback()

            raise

        finally:
            if cursor is not None:
                cursor.close()

            if conexao is not None and conexao.is_connected():
                conexao.close()
