from pydantic import BaseModel, Field


class RecipientCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    department: str | None = Field(None, max_length=128)


class RecipientUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=128)
    department: str | None = Field(None, max_length=128)
    is_active: bool | None = None


class RecipientResponse(BaseModel):
    id: int
    name: str
    department: str | None
    is_active: bool
