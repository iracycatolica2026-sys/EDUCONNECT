
from pydantic import BaseModel, Field


# Estrutura e validação dos dados de inscrição
class InscricaoEntrada(BaseModel):

    id_participante: int = Field(
        gt=0
    )

    id_evento: int = Field(
        gt=0
    )
