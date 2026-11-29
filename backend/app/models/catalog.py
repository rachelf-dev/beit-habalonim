"""Developer Header
HE: מודלי הקטלוג: קטגוריות, מוצרים, תמונות מוצר, קבוצות אפשרויות ואפשרויות עם תוספת מחיר; כל בלון
HE: הוא מוצר נפרד.
HE: ישמשו את נקודות הקצה של הקטלוג (משימה 7) ושל ניהול הקטלוג (משימה 10); אין להם נקודות קצה.
EN: Catalog models: categories, products, product images, option groups and options with price
EN: deltas; every balloon is its own product (a number balloon has a required digit group).
EN: Used by the catalog endpoints (Task 7) and catalog admin (Task 10); no endpoints.
"""

from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, Money, created_at_column


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    display_order: Mapped[int] = mapped_column(default=0, server_default="0")
    image_url: Mapped[str | None] = mapped_column(String(500))
    is_visible: Mapped[bool] = mapped_column(default=True, server_default="true")

    products: Mapped[list["Product"]] = relationship(back_populates="category")


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("base_price >= 0", name="base_price_non_negative"),
        CheckConstraint(
            "max_text_words IS NULL OR max_text_words > 0", name="max_text_words_positive"
        ),
        CheckConstraint(
            "NOT allows_custom_text OR max_text_words IS NOT NULL",
            name="custom_text_has_word_limit",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id", ondelete="RESTRICT"), index=True
    )
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text, default="", server_default="")
    base_price: Mapped[Decimal] = mapped_column(Money)
    in_stock: Mapped[bool] = mapped_column(default=True, server_default="true")
    allows_custom_text: Mapped[bool] = mapped_column(default=False, server_default="false")
    max_text_words: Mapped[int | None]
    created_at: Mapped[created_at_column]

    category: Mapped[Category] = relationship(back_populates="products")
    images: Mapped[list["ProductImage"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ProductImage.display_order",
    )
    option_groups: Mapped[list["ProductOptionGroup"]] = relationship(
        back_populates="product",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ProductOptionGroup.display_order",
    )


class ProductImage(Base):
    __tablename__ = "product_images"

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    r2_url: Mapped[str] = mapped_column(String(500))
    display_order: Mapped[int] = mapped_column(default=0, server_default="0")

    product: Mapped[Product] = relationship(back_populates="images")


class ProductOptionGroup(Base):
    __tablename__ = "product_option_groups"

    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    group_name: Mapped[str] = mapped_column(String(80))
    is_required: Mapped[bool] = mapped_column(default=False, server_default="false")
    display_order: Mapped[int] = mapped_column(default=0, server_default="0")

    product: Mapped[Product] = relationship(back_populates="option_groups")
    options: Mapped[list["ProductOption"]] = relationship(
        back_populates="group",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ProductOption.display_order",
    )


class ProductOption(Base):
    __tablename__ = "product_options"

    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(
        ForeignKey("product_option_groups.id", ondelete="CASCADE"), index=True
    )
    option_value: Mapped[str] = mapped_column(String(80))
    price_delta: Mapped[Decimal] = mapped_column(Money, default=Decimal("0"), server_default="0")
    display_order: Mapped[int] = mapped_column(default=0, server_default="0")

    group: Mapped[ProductOptionGroup] = relationship(back_populates="options")
