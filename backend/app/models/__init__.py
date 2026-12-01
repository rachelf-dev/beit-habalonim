"""Developer Header
HE: מייבא את כל מודלי מסד הנתונים כדי ש-Alembic ו-SQLAlchemy יכירו את כל הטבלאות.
HE: משמש את המיגרציות ואת שאר הקוד בשרת; אין לו נקודות קצה.
EN: Imports every database model so Alembic and SQLAlchemy see all tables.
EN: Used by migrations and the rest of the backend; no endpoints.
"""

from app.models.admins import Admin, AdminLoginAttempt
from app.models.auth import LoginCode
from app.models.catalog import Category, Product, ProductImage, ProductOption, ProductOptionGroup
from app.models.notifications import NotificationLog, NotificationOutbox
from app.models.orders import Order, OrderItem, OrderMessage, OrderStatusHistory
from app.models.settings import StoreSettings
from app.models.users import User

__all__ = [
    "Admin",
    "AdminLoginAttempt",
    "Category",
    "LoginCode",
    "NotificationLog",
    "NotificationOutbox",
    "Order",
    "OrderItem",
    "OrderMessage",
    "OrderStatusHistory",
    "Product",
    "ProductImage",
    "ProductOption",
    "ProductOptionGroup",
    "StoreSettings",
    "User",
]
