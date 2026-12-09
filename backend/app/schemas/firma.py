from pydantic import BaseModel, ConfigDict, Field


class FirmaBase(BaseModel):
    name: str
    trade_name: str | None = Field(default=None, max_length=255)
    document: str | None = None
    state_registration: str | None = None
    city: str | None = None
    contact: str | None = None


class FirmaCreate(FirmaBase):
    pass


class FirmaRead(FirmaBase):
    id: int

    model_config = ConfigDict(from_attributes=True)
