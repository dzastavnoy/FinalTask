from app.api.v1 import auth, products, recipients, operations

__all__ = ["auth_router", "products_router", "recipients_router", "operations_router"]

auth_router = auth.router
products_router = products.router
recipients_router = recipients.router
operations_router = operations.router
