
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Literal


# Estrutura e validação dos dados de eventos
class EventoEntrada(BaseModel):

    titulo: str = Field(
        min_length=3,
        max_length=180
    )

    data_inicio: datetime

    data_fim: datetime

    capacidade_maxima: int = Field(
        gt=0
    )

    situacao: Literal[
        "PLANEJADO",
        "ABERTO",
        "ENCERRADO",
        "CANCELADO"
    ]
