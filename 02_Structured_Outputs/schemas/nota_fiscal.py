"""
Schema para extração de notas fiscais.
"""
from pydantic import BaseModel, Field


class Item(BaseModel):
    descricao: str
    quantidade: int = Field(ge=1)
    valor_unitario: float = Field(ge=0)
    valor_total: float = Field(ge=0)


class NotaFiscal(BaseModel):
    emitente: str
    cnpj: str = Field(pattern=r'^\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}$')
    data_emissao: str
    itens: list[Item] = Field(min_length=1)
    valor_total: float = Field(ge=0)
