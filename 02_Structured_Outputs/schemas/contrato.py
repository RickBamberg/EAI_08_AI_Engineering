"""
Schema para extração de contratos.
"""
from pydantic import BaseModel, Field


class Clausula(BaseModel):
    numero: str = Field(description="Ex: 1ª, 2ª, 3ª")
    titulo: str
    resumo: str = Field(max_length=200)


class Contrato(BaseModel):
    partes: list[str] = Field(min_length=2)
    objeto: str
    valor: str = Field(description="Valor em R$")
    prazo: str
    clausulas: list[Clausula] = Field(min_length=1)
