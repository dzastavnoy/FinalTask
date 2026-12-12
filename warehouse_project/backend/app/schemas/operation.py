from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class OperationItemCreate(BaseModel):
    product_id: int = Field(..., gt=0)
    quantity: Decimal = Field(..., ne=0)


class OperationCreate(BaseModel):
    op_type: str = Field(..., pattern=r"^(RECEIPT|ISSUE|RETURN|WRITEOFF|ADJUSTMENT)$")
    items: list[OperationItemCreate] = Field(..., min_length=1)
    recipient_id: int | None = None
    comment: str | None = None


class CancelRequest(BaseModel):
    cancel_reason: str = Field(..., min_length=1, max_length=512)


class OperationItemResponse(BaseModel):
    id: int
    operation_id: int
    product_id: int
    qty_delta: Decimal


class OperationResponse(BaseModel):
    id: int
    op_type: str
    user_id: int
    recipient_id: int | None
    comment: str | None
    is_cancelled: bool
    cancelled_by_user_id: int | None
    cancelled_at: datetime | None
    cancel_reason: str | None
    created_at: datetime
    items: list[OperationItemResponse]
