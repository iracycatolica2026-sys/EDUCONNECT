
# Imagem base do Python
FROM python:3.12-slim

# Diretório de trabalho dentro do contêiner
WORKDIR /app

# Copia as dependências
COPY requirements.txt .

# Instala as bibliotecas do projeto
RUN pip install --no-cache-dir -r requirements.txt

# Copia o código da aplicação
COPY app/ ./app/

# Porta utilizada pela API
EXPOSE 8000

# Inicializa a aplicação
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
