import os

import mysql.connector
from dotenv import load_dotenv

# Carrega as variáveis do arquivo .env
load_dotenv()


# Função responsável por criar a conexão
def conectar_banco():

    conexao = mysql.connector.connect(

        host=os.getenv("DB_HOST"),

        port=int(os.getenv("DB_PORT", "3306")),

        user=os.getenv("DB_USER"),

        password=os.getenv("DB_PASSWORD"),

        database=os.getenv("DB_NAME")

    )

    return conexao


# Teste inicial da conexão
if __name__ == "__main__":

    try:

        conexao = conectar_banco()

        if conexao.is_connected():

            print("Conexão com o MySQL realizada com sucesso!")

            print("Banco conectado:", conexao.database)

        conexao.close()

        print("Conexão encerrada.")

    except mysql.connector.Error as erro:

        print("Erro ao conectar ao MySQL:")
        print(erro)
