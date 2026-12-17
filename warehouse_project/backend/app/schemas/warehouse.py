from datetime import datetime

from pydantic import BaseModel, Field


class WarehouseCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)


class WarehouseUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=128)
    is_active: bool | None = None


class WarehouseResponse(BaseModel):
    id: int
    name: str
    is_active: bool
    created_at: datetime


class ProductWarehouseBalance(BaseModel):
    product_id: int
    product_name: str
    warehouse_id: int
    warehouse_name: str
    quantity: float
