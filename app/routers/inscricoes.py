
from fastapi import APIRouter, HTTPException

from app.schemas.inscricao import InscricaoEntrada
from app.services.inscricao_service import InscricaoService


router = APIRouter(
    prefix="/inscricoes",
    tags=["Inscrições"]
)


# Realizar inscrição em um evento
@router.post("/", status_code=201)
def realizar_inscricao(inscricao: InscricaoEntrada):

    try:
        resultado = InscricaoService.realizar_inscricao(
            inscricao.id_participante,
            inscricao.id_evento
        )

        return resultado

    except LookupError as erro:
        raise HTTPException(
            status_code=404,
            detail=str(erro)
        )

    except ValueError as erro:
        raise HTTPException(
            status_code=409,
            detail=str(erro)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao realizar inscrição."
        )


# Cancelar uma inscrição
@router.patch("/{id_inscricao}/cancelar")
def cancelar_inscricao(id_inscricao: int):

    if id_inscricao <= 0:
        raise HTTPException(
            status_code=400,
            detail="O identificador da inscrição deve ser positivo."
        )

    try:
        resultado = InscricaoService.cancelar_inscricao(
            id_inscricao
        )

        return resultado

    except LookupError as erro:
        raise HTTPException(
            status_code=404,
            detail=str(erro)
        )

    except ValueError as erro:
        raise HTTPException(
            status_code=409,
            detail=str(erro)
        )

    except Exception as erro:
        print("ERRO AO CANCELAR INSCRIÇÃO:", repr(erro))

        raise HTTPException(
            status_code=500,
            detail="Erro interno ao cancelar inscrição."
        )