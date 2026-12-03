
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.routers import (
    participantes,
    eventos,
    inscricoes,
    relatorios
)

# Caminho da interface
BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

# Criando a aplicação FastAPI
app = FastAPI(
    title="EduConnect API",
    description="API para gerenciamento de eventos acadêmicos",
    version="1.0.0"
)

# Disponibilizando arquivos CSS e JavaScript
app.mount(
    "/static",
    StaticFiles(directory=FRONTEND_DIR),
    name="static"
)

# Rota inicial original, preservada
@app.get("/")
def inicio():
    return {
        "mensagem": "API EduConnect funcionando!"
    }

# Nova página visual
@app.get("/painel", include_in_schema=False)
def painel():
    return FileResponse(FRONTEND_DIR / "index.html")

# Registrando as rotas originais
app.include_router(participantes.router)
app.include_router(eventos.router)
app.include_router(inscricoes.router)
app.include_router(relatorios.router)
