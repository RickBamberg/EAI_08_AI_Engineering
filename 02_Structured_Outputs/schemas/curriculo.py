"""
Schema para extração de currículos.
"""
from pydantic import BaseModel, Field
from typing import Optional


class Experiencia(BaseModel):
    empresa: str
    cargo: str
    periodo: str = Field(description="Ex: 2015-2020 ou 2018-atual")


class Curriculo(BaseModel):
    nome: str = Field(min_length=3, max_length=100)
    data_nascimento: Optional[str] = Field(default=None, description="Formato YYYY-MM-DD")
    formacao: str
    experiencias: list[Experiencia] = Field(default_factory=list)
    email: Optional[str] = None
    telefone: Optional[str] = None
