"""Developer Header
HE: נקודות קצה ציבוריות לקטלוג: קטגוריות מוצגות, רשימת מוצרים עם חיפוש חופשי וסינון לפי קטגוריה
HE: ותקציב, פרטי מוצר עם קבוצות האפשרויות, וחישוב מחיר בשרת לבחירה בעמוד המוצר.
HE: GET /api/categories, GET /api/products, GET /api/products/{id}, POST /api/products/{id}/quote;
HE: משמשות את התפריט, עמוד הבית, עמודי הקטגוריה והחיפוש ועמוד המוצר בצד הלקוח.
EN: Public catalog endpoints: visible categories, the product list with free-text search and
EN: category and budget filters, product detail with option groups, and a server-side price quote
EN: for the product page selection. GET /api/categories, GET /api/products,
EN: GET /api/products/{id}, POST /api/products/{id}/quote; used by the client menu, home, category,
EN: search and product pages.
"""

from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import Select, func, select
from sqlalchemy.orm import selectinload

from app.api.deps import SessionDep
from app.domain.pricing import (
    MAX_QUANTITY,
    PricingError,
    PricingErrorCode,
    from_price,
    line_total,
    price_line,
)
from app.models.catalog import Category, Product, ProductImage, ProductOption, ProductOptionGroup

router = APIRouter(prefix="/api", tags=["catalog"])

PRODUCT_NOT_FOUND = "המוצר לא נמצא."
SEARCH_MAX_LENGTH = 100
LIST_LIMIT = 200
CUSTOM_TEXT_MAX_LENGTH = 500  # Request-size guard only; the customer rule is the word limit.


# ----- Schemas ------------------------------------------------------------------------------


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    image_url: str | None


class ProductCardOut(BaseModel):
    id: int
    name: str
    category_id: int
    image_url: str | None
    from_price: Decimal
    in_stock: bool
    has_options: bool  # False: the card can add it to the cart directly (SPEC 5.2).


class OptionOut(BaseModel):
    id: int
    value: str
    price_delta: Decimal


class OptionGroupOut(BaseModel):
    id: int
    name: str
    is_required: bool
    options: list[OptionOut]


class ProductDetailOut(BaseModel):
    id: int
    name: str
    description: str
    category_id: int
    category_name: str
    base_price: Decimal
    from_price: Decimal
    in_stock: bool
    allows_custom_text: bool
    max_text_words: int | None
    images: list[str]
    option_groups: list[OptionGroupOut]


class QuoteIn(BaseModel):
    option_ids: list[int] = Field(default_factory=list, max_length=50)
    custom_text: str | None = Field(default=None, max_length=CUSTOM_TEXT_MAX_LENGTH)
    quantity: int = Field(default=1, ge=1, le=MAX_QUANTITY)


class QuoteOut(BaseModel):
    unit_price: Decimal
    quantity: int
    line_total: Decimal
    option_ids: list[int]
    custom_text: str | None


# ----- Helpers ------------------------------------------------------------------------------


def pricing_error_message(error: PricingError, product: Product) -> str:
    """The Hebrew message for a pricing error (also used by the cart in Task 8)."""
    group = error.group_name or ""
    match error.code:
        case PricingErrorCode.OUT_OF_STOCK:
            return "המוצר אזל מהמלאי כרגע."
        case PricingErrorCode.UNKNOWN_OPTION:
            return "אחת האפשרויות שנבחרו כבר לא זמינה. נא לרענן את הדף ולבחור שוב."
        case PricingErrorCode.MISSING_REQUIRED:
            return f"נא לבחור {group}."
        case PricingErrorCode.TOO_MANY_IN_GROUP:
            return f"אפשר לבחור אפשרות אחת בלבד עבור {group}."
        case PricingErrorCode.TEXT_NOT_ALLOWED:
            return "למוצר הזה אין כיתוב אישי."
        case PricingErrorCode.TOO_MANY_WORDS:
            return f"הכיתוב יכול להכיל עד {product.max_text_words} מילים."
        case PricingErrorCode.NEGATIVE_PRICE:
            return "לא ניתן לחשב מחיר למוצר הזה כרגע."


def _escape_like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def from_price_column() -> Select[int, Decimal]:
    """Per product: base price + the cheapest option of each required group (SQL twin of
    app.domain.pricing.from_price)."""
    group_min = (
        select(
            ProductOptionGroup.product_id.label("product_id"),
            func.min(ProductOption.price_delta).label("cheapest"),
        )
        .join(ProductOption, ProductOption.group_id == ProductOptionGroup.id)
        .where(ProductOptionGroup.is_required.is_(True))
        .group_by(ProductOptionGroup.id)
        .subquery()
    )
    extra = (
        select(group_min.c.product_id, func.sum(group_min.c.cheapest).label("extra"))
        .group_by(group_min.c.product_id)
        .subquery()
    )
    return select(
        Product.id.label("product_id"),
        (Product.base_price + func.coalesce(extra.c.extra, 0)).label("from_price"),
    ).outerjoin(extra, extra.c.product_id == Product.id)


async def _visible_product(session: SessionDep, product_id: int) -> Product:
    product = await session.scalar(
        select(Product)
        .join(Category, Category.id == Product.category_id)
        .where(Product.id == product_id, Category.is_visible.is_(True))
        .options(
            selectinload(Product.category),
            selectinload(Product.images),
            selectinload(Product.option_groups).selectinload(ProductOptionGroup.options),
        )
    )
    if product is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=PRODUCT_NOT_FOUND)
    return product


# ----- Endpoints ----------------------------------------------------------------------------


@router.get("/categories")
async def list_categories(session: SessionDep) -> list[CategoryOut]:
    rows = await session.scalars(
        select(Category)
        .where(Category.is_visible.is_(True))
        .order_by(Category.display_order, Category.id)
    )
    return [CategoryOut.model_validate(row) for row in rows]


@router.get("/products")
async def list_products(
    session: SessionDep,
    q: Annotated[str | None, Query(max_length=SEARCH_MAX_LENGTH)] = None,
    category_id: Annotated[int | None, Query(ge=1)] = None,
    max_price: Annotated[Decimal | None, Query(ge=0, max_digits=10, decimal_places=2)] = None,
) -> list[ProductCardOut]:
    """In-stock products of visible categories. Out-of-stock products are hidden from lists
    (SPEC 5.2); their page still opens from a direct link, marked as sold out."""
    prices = from_price_column().subquery()
    first_image = (
        select(ProductImage.r2_url)
        .where(ProductImage.product_id == Product.id)
        .order_by(ProductImage.display_order, ProductImage.id)
        .limit(1)
        .scalar_subquery()
    )
    has_groups = (
        select(ProductOptionGroup.id).where(ProductOptionGroup.product_id == Product.id).exists()
    )
    query = (
        select(
            Product,
            prices.c.from_price,
            first_image.label("image_url"),
            (has_groups | Product.allows_custom_text).label("has_options"),
        )
        .join(Category, Category.id == Product.category_id)
        .join(prices, prices.c.product_id == Product.id)
        .where(Category.is_visible.is_(True), Product.in_stock.is_(True))
    )
    words = (q or "").split()
    for word in words:
        pattern = f"%{_escape_like(word)}%"
        query = query.where(
            Product.name.ilike(pattern, escape="\\")
            | Product.description.ilike(pattern, escape="\\")
        )
    if category_id is not None:
        query = query.where(Product.category_id == category_id)
    if max_price is not None:
        query = query.where(prices.c.from_price <= max_price)
    query = query.order_by(Category.display_order, Product.name, Product.id).limit(LIST_LIMIT)

    rows = (await session.execute(query)).all()
    return [
        ProductCardOut(
            id=product.id,
            name=product.name,
            category_id=product.category_id,
            image_url=image_url,
            from_price=price,
            in_stock=product.in_stock,
            has_options=has_options,
        )
        for product, price, image_url, has_options in rows
    ]


@router.get("/products/{product_id}")
async def product_detail(product_id: int, session: SessionDep) -> ProductDetailOut:
    product = await _visible_product(session, product_id)
    return ProductDetailOut(
        id=product.id,
        name=product.name,
        description=product.description,
        category_id=product.category_id,
        category_name=product.category.name,
        base_price=product.base_price,
        from_price=from_price(product),
        in_stock=product.in_stock,
        allows_custom_text=product.allows_custom_text,
        max_text_words=product.max_text_words if product.allows_custom_text else None,
        images=[image.r2_url for image in product.images],
        option_groups=[
            OptionGroupOut(
                id=group.id,
                name=group.group_name,
                is_required=group.is_required,
                options=[
                    OptionOut(id=o.id, value=o.option_value, price_delta=o.price_delta)
                    for o in group.options
                ],
            )
            for group in product.option_groups
        ],
    )


@router.post("/products/{product_id}/quote")
async def quote_product(product_id: int, body: QuoteIn, session: SessionDep) -> QuoteOut:
    """Validate a selection and return its server-computed prices. Changes nothing."""
    product = await _visible_product(session, product_id)
    try:
        line = price_line(product, body.option_ids, body.custom_text)
    except PricingError as error:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, detail=pricing_error_message(error, product)
        ) from error
    return QuoteOut(
        unit_price=line.unit_price,
        quantity=body.quantity,
        line_total=line_total(line.unit_price, body.quantity),
        option_ids=list(line.option_ids),
        custom_text=line.custom_text,
    )
