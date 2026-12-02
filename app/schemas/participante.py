
from pydantic import BaseModel, EmailStr, Field


# Estrutura e validação dos dados de participantes
class ParticipanteEntrada(BaseModel):

    nome: str = Field(
        min_length=3,
        max_length=180
    )

    email: EmailStr
