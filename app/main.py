
from fastapi import FastAPI

from app.routers import (
    participantes,
    eventos,
    inscricoes,
    relatorios
)


# Criando a aplicação FastAPI
app = FastAPI(
    title="EduConnect API",
    description="API para gerenciamento de eventos acadêmicos",
    version="1.0.0"
)


# Rota inicial
@app.get("/")
def inicio():
    return {
        "mensagem": "API EduConnect funcionando!"
    }


# Registrando as rotas
app.include_router(participantes.router)
app.include_router(eventos.router)
app.include_router(inscricoes.router)
app.include_router(relatorios.router)



