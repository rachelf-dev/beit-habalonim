"""Developer Header
HE: סקריפט נתוני פיתוח: יוצר קטגוריות, מוצרים לדוגמה (כולל בלון מספר עם בחירת ספרה ומיילר עם כיתוב)
HE: ושורת הגדרות החנות. אפשר להריץ אותו שוב בלי ליצור כפילויות.
HE: מופעל בפקודה python -m app.scripts.seed; אין לו נקודות קצה, ואסור להריץ אותו בסביבת ייצור.
EN: Development seed script: creates categories, sample products (including a number balloon with a
EN: digit picker and a custom-text mailer) and the store settings row. Safe to run more than once.
EN: Run with `python -m app.scripts.seed`; no endpoints, and it refuses to run in production.
"""

import asyncio
from dataclasses import dataclass, field
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.session import get_sessionmaker
from app.models import Category, Product, ProductOption, ProductOptionGroup, StoreSettings
from app.models.settings import STORE_SETTINGS_ID

# SPEC section 5.1 category menu, in display order.
CATEGORY_NAMES = (
    "חלקים",
    "מודפסים",
    "מיילרים",
    "מספרים",
    "שקוף",
    "לבבות",
    "זרי שולחן",
    "פרלינים",
)


@dataclass(frozen=True)
class GroupSeed:
    name: str
    required: bool
    options: tuple[tuple[str, Decimal], ...]


@dataclass(frozen=True)
class ProductSeed:
    category: str
    name: str
    description: str
    base_price: Decimal
    in_stock: bool = True
    max_text_words: int | None = None
    groups: tuple[GroupSeed, ...] = field(default_factory=tuple)


ZERO = Decimal("0")

PRODUCTS = (
    ProductSeed(
        category="חלקים",
        name="בלון הליום חלק",
        description="בלון לטקס חלק במילוי הליום.",
        base_price=Decimal("8.00"),
        groups=(
            GroupSeed(
                "צבע",
                True,
                (("אדום", ZERO), ("כחול", ZERO), ("ורוד", ZERO), ("זהב", ZERO), ("כסף", ZERO)),
            ),
            GroupSeed("גודל", True, (('30 ס"מ', ZERO), ('45 ס"מ', Decimal("7.00")))),
        ),
    ),
    ProductSeed(
        category="מספרים",
        name="בלון מספר",
        description="בלון מספר מנייר כסף. בוחרים ספרה, צבע וגודל.",
        base_price=Decimal("25.00"),
        groups=(
            GroupSeed("ספרה", True, tuple((str(digit), ZERO) for digit in range(10))),
            GroupSeed("צבע", True, (("זהב", ZERO), ("כסף", ZERO), ("ורוד", ZERO))),
            GroupSeed("גודל", True, (('40 ס"מ', ZERO), ('100 ס"מ', Decimal("20.00")))),
        ),
    ),
    ProductSeed(
        category="מיילרים",
        name="מיילר עם כיתוב אישי",
        description="בלון מיילר עם כיתוב אישי של עד 4 מילים. רק הגודל משפיע על המחיר.",
        base_price=Decimal("30.00"),
        max_text_words=4,
        groups=(
            GroupSeed("גודל", True, (('45 ס"מ', ZERO), ('60 ס"מ', Decimal("15.00")))),
            GroupSeed("גופן", True, (("עגול", ZERO), ("כתב יד", ZERO))),
            GroupSeed("צבע אותיות", True, (("לבן", ZERO), ("זהב", ZERO), ("שחור", ZERO))),
        ),
    ),
    ProductSeed(
        category="לבבות",
        name="בלון לב",
        description="בלון לב מנייר כסף.",
        base_price=Decimal("15.00"),
        groups=(GroupSeed("צבע", True, (("אדום", ZERO), ("ורוד", ZERO), ("זהב", ZERO))),),
    ),
    ProductSeed(
        category="מודפסים",
        name="בלון מודפס יום הולדת שמח",
        description='בלון מודפס בכיתוב "יום הולדת שמח".',
        base_price=Decimal("12.00"),
        in_stock=False,
    ),
    ProductSeed(
        category="פרלינים",
        name="קופסת פרלינים",
        description="קופסת פרלינים מעוצבת.",
        base_price=Decimal("45.00"),
    ),
    ProductSeed(
        category="שקוף",
        name="בלון בובו שקוף",
        description="בלון שקוף עם נוצות או קונפטי בפנים.",
        base_price=Decimal("35.00"),
        groups=(
            GroupSeed("מילוי", True, (("קונפטי זהב", ZERO), ("נוצות לבנות", Decimal("5.00")))),
            GroupSeed("סרט", False, (("סרט זהב", Decimal("3.00")), ("סרט כסף", Decimal("3.00")))),
        ),
    ),
    ProductSeed(
        category="זרי שולחן",
        name="מעמד בלונים לשולחן",
        description="מעמד שולחני עם בלון אחד מעל משקולת מעוצבת.",
        base_price=Decimal("22.00"),
        groups=(GroupSeed("צבע", True, (("תכלת", ZERO), ("ורוד", ZERO), ("לבן", ZERO))),),
    ),
    ProductSeed(
        category="מיילרים",
        name="מיילר כוכב",
        description="בלון מיילר בצורת כוכב.",
        base_price=Decimal("18.00"),
    ),
)

DEV_OPENING_HOURS = {
    "sun": [{"open": "09:00", "close": "19:00"}],
    "mon": [{"open": "09:00", "close": "19:00"}],
    "tue": [{"open": "09:00", "close": "19:00"}],
    "wed": [{"open": "09:00", "close": "19:00"}],
    "thu": [{"open": "09:00", "close": "19:00"}],
    "fri": [{"open": "08:30", "close": "13:30"}],
    "sat": [],
}


async def seed(session: AsyncSession) -> None:
    """Insert dev data that is missing. Existing rows (matched by name) are left alone."""
    categories: dict[str, Category] = {
        c.name: c for c in (await session.scalars(select(Category))).all()
    }
    for order, name in enumerate(CATEGORY_NAMES):
        if name not in categories:
            categories[name] = Category(name=name, display_order=order)
            session.add(categories[name])
    await session.flush()

    existing_products = set((await session.scalars(select(Product.name))).all())
    for spec in PRODUCTS:
        if spec.name in existing_products:
            continue
        product = Product(
            category=categories[spec.category],
            name=spec.name,
            description=spec.description,
            base_price=spec.base_price,
            in_stock=spec.in_stock,
            allows_custom_text=spec.max_text_words is not None,
            max_text_words=spec.max_text_words,
            option_groups=[
                ProductOptionGroup(
                    group_name=group.name,
                    is_required=group.required,
                    display_order=group_order,
                    options=[
                        ProductOption(option_value=value, price_delta=delta, display_order=i)
                        for i, (value, delta) in enumerate(group.options)
                    ],
                )
                for group_order, group in enumerate(spec.groups)
            ],
        )
        session.add(product)

    if await session.get(StoreSettings, STORE_SETTINGS_ID) is None:
        session.add(
            StoreSettings(
                id=STORE_SETTINGS_ID,
                flat_shipping_fee=Decimal("25.00"),
                opening_hours=DEV_OPENING_HOURS,
                store_name="בית הבלונים",
                store_phone="000-0000000",
                store_address="כתובת החנות (לפיתוח בלבד)",
            )
        )
    await session.flush()


async def main() -> None:
    if get_settings().app_env == "production":
        raise SystemExit("The seed script is for development only.")
    async with get_sessionmaker()() as session:
        await seed(session)
        await session.commit()
    print("Seed data is in place.")


if __name__ == "__main__":
    asyncio.run(main())
