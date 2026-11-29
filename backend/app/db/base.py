"""Developer Header
HE: מודול הבסיס של מסד הנתונים: מחלקת Base של SQLAlchemy, מוסכמות שמות לאילוצים ועזרים לעמודות כסף,
HE: זמן ו-Enum.
HE: משמש את כל המודלים ב-app/models ואת המיגרציות של Alembic; אין לו נקודות קצה.
EN: Database base module: the SQLAlchemy Base, constraint naming conventions, and helpers for
EN: money, timestamp and enum columns. Used by every model in app/models and by Alembic; no
EN: endpoints.
"""

from datetime import datetime
from enum import StrEnum
from typing import Annotated

from sqlalchemy import DateTime, Enum, MetaData, Numeric, func
from sqlalchemy.orm import DeclarativeBase, mapped_column

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


# Money in ILS: exact Numeric, never float.
Money = Numeric(10, 2, asdecimal=True)

created_at_column = Annotated[
    datetime,
    mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False),
]


def str_enum(enum_cls: type[StrEnum], name: str) -> Enum:
    """Enum stored as VARCHAR with a CHECK constraint, keyed by the member values."""
    return Enum(
        enum_cls,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=32,
        validate_strings=True,
        values_callable=lambda e: [m.value for m in e],
    )
