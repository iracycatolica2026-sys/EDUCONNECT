
from app.database import conectar_banco

conexao = None
cursor = None

try:
    conexao = conectar_banco()
    cursor = conexao.cursor()

    cursor.execute(
        """
        UPDATE inscricao
        SET situacao = %s
        WHERE id_inscricao = %s
        """,
        ("CANCELADA", 1)
    )

    print("Registros afetados:", cursor.rowcount)

    conexao.rollback()

    print("UPDATE testado com sucesso!")
    print("ROLLBACK executado. Nenhuma alteração foi salva.")

except Exception as erro:
    print("Erro durante o teste:", repr(erro))

finally:
    if cursor is not None:
        cursor.close()

    if conexao is not None and conexao.is_connected():
        conexao.close()
