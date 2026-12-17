from datetime import datetime

from pydantic import BaseModel


class OperationItemCreate(BaseModel):
    product_id: int
    quantity: int


class OperationCreate(BaseModel):
    op_type: str
    items: list[OperationItemCreate]
    recipient_id: int | None = None
    comment: str | None = None
    warehouse_id: int | None = None
    source_warehouse_id: int | None = None
    target_warehouse_id: int | None = None


class CancelRequest(BaseModel):
    cancel_reason: str


class OperationItemResponse(BaseModel):
    id: int
    operation_id: int
    product_id: int
    warehouse_id: int | None
    qty_delta: int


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
