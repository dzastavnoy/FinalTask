from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class ProductCreate(BaseModel):
    sku: str = Field(..., min_length=1, max_length=64)
    barcode: str | None = Field(None, max_length=64)
    name: str = Field(..., min_length=1, max_length=255)
    unit: str = Field(default="шт", max_length=16)
    min_stock: Decimal = Field(default=Decimal("0"), ge=0)


class ProductUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    unit: str | None = Field(None, max_length=16)
    min_stock: Decimal | None = Field(None, ge=0)
    barcode: str | None = Field(None, max_length=64)


class ProductResponse(BaseModel):
    id: int
    sku: str
    barcode: str | None
    name: str
    unit: str
    min_stock: Decimal
    is_archived: bool
    created_at: datetime
