from pydantic import BaseModel, ConfigDict, Field


class ProdutorBase(BaseModel):
    name: str
    trade_name: str | None = Field(default=None, max_length=255)
    document: str | None = None
    state_registration: str | None = None
    city: str | None = None
    contact: str | None = None
    uses_own_packaging: bool = False


class ProdutorCreate(ProdutorBase):
    pass


class ProdutorRead(ProdutorBase):
    id: int

    model_config = ConfigDict(from_attributes=True)
