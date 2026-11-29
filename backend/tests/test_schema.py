"""Developer Header
HE: בדיקות לסכמת מסד הנתונים: תמונת המצב של פריט הזמנה לא משתנה אחרי עריכה או מחיקה של מוצר, אילוצי
HE: הלקוחות,
HE: ההזמנות וההגדרות נאכפים במסד, וסקריפט נתוני הפיתוח רץ פעמיים בלי כפילויות.
HE: בודקות את app/models, app/domain/order_snapshot.py ו-app/scripts/seed.py; אין נקודות קצה.
EN: Database schema tests: an order item snapshot does not change after a product is edited or
EN: deleted, user, order and settings constraints are enforced by the database, and the seed script
EN: runs twice without duplicates. Tests app/models, app/domain/order_snapshot.py and
EN: app/scripts/seed.py; no endpoints.
"""

from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.timezone import now_in_store_tz
from app.domain.enums import Actor, Channel, DeliveryType
from app.domain.order_snapshot import UnknownOptionError, build_order_item
from app.domain.order_status import INITIAL_STATUS, OrderStatus
from app.models import (
    Category,
    Order,
    OrderItem,
    OrderStatusHistory,
    Product,
    ProductOption,
    ProductOptionGroup,
    StoreSettings,
    User,
)
from app.scripts.seed import CATEGORY_NAMES, PRODUCTS, seed


async def _make_number_balloon(session: AsyncSession) -> Product:
    category = Category(name="מספרים-בדיקה")
    product = Product(
        category=category,
        name="בלון מספר",
        base_price=Decimal("25.00"),
        option_groups=[
            ProductOptionGroup(
                group_name="ספרה",
                is_required=True,
                display_order=0,
                options=[ProductOption(option_value=str(d), display_order=d) for d in range(10)],
            ),
            ProductOptionGroup(
                group_name="גודל",
                is_required=True,
                display_order=1,
                options=[
                    ProductOption(option_value='40 ס"מ', price_delta=Decimal("0")),
                    ProductOption(
                        option_value='100 ס"מ', price_delta=Decimal("20.00"), display_order=1
                    ),
                ],
            ),
        ],
    )
    session.add(product)
    await session.flush()
    return product


def _make_order(user: User, **overrides: object) -> Order:
    now = now_in_store_tz()
    values: dict[str, object] = {
        "user": user,
        "delivery_type": DeliveryType.PICKUP,
        "requested_datetime": now + timedelta(days=2),
        "total_amount": Decimal("45.00"),
        "customer_name_snapshot": "ישראלה ישראלי",
        "terms_accepted_at": now,
    }
    values.update(overrides)
    order = Order()
    for key, value in values.items():
        setattr(order, key, value)
    return order


def _user(email: str = "customer@example.com") -> User:
    return User(email=email, preferred_channel=Channel.EMAIL)


async def test_snapshot_survives_product_edit_and_delete(session: AsyncSession) -> None:
    product = await _make_number_balloon(session)
    digit_group, size_group = product.option_groups
    seven = digit_group.options[7]
    large = size_group.options[1]

    item = build_order_item(product, [large.id, seven.id], quantity=2, unit_price=Decimal("45.00"))
    order = _make_order(_user(), items=[item])
    order.status_history = [
        OrderStatusHistory(from_status=None, to_status=INITIAL_STATUS, changed_by=Actor.CUSTOMER)
    ]
    session.add(order)
    await session.flush()

    expected_options = [
        {"group_name": "ספרה", "option_value": "7", "price_delta": "0.00"},
        {"group_name": "גודל", "option_value": '100 ס"מ', "price_delta": "20.00"},
    ]
    assert item.selected_options_snapshot == expected_options

    # Edit the catalog: name, base price, option value and price delta.
    product.name = "בלון מספר ענק"
    product.base_price = Decimal("99.00")
    seven.option_value = "שבע"
    large.price_delta = Decimal("50.00")
    await session.flush()
    session.expire(item)
    await session.refresh(item)

    assert item.product_name_snapshot == "בלון מספר"
    assert item.unit_price_snapshot == Decimal("45.00")
    assert item.selected_options_snapshot == expected_options

    # Delete the product: the order item stays, only the back-reference is cleared.
    await session.delete(product)
    await session.flush()
    session.expire(item)
    await session.refresh(item)

    assert item.product_id is None
    assert item.product_name_snapshot == "בלון מספר"
    assert item.selected_options_snapshot == expected_options
    assert await session.scalar(select(func.count()).select_from(OrderItem)) == 1


async def test_snapshot_rejects_options_of_another_product(session: AsyncSession) -> None:
    product = await _make_number_balloon(session)
    other = Product(category=product.category, name="אחר", base_price=Decimal("1.00"))
    other.option_groups = [
        ProductOptionGroup(group_name="צבע", options=[ProductOption(option_value="אדום")])
    ]
    session.add(other)
    await session.flush()
    foreign_option_id = other.option_groups[0].options[0].id

    with pytest.raises(UnknownOptionError):
        build_order_item(product, [foreign_option_id], quantity=1, unit_price=Decimal("25.00"))


async def test_new_order_defaults(session: AsyncSession) -> None:
    order = _make_order(_user())
    session.add(order)
    await session.flush()
    await session.refresh(order)

    assert order.status is OrderStatus.PENDING_APPROVAL
    assert order.shipping_fee_snapshot == Decimal("0.00")
    assert order.payment_info is None
    assert order.terms_accepted_at is not None
    assert order.created_at.tzinfo is not None


async def _expect_integrity_error(session: AsyncSession, *objects: object) -> None:
    session.add_all(objects)
    with pytest.raises(IntegrityError):
        await session.flush()
    await session.rollback()


async def test_user_needs_an_identifier(session: AsyncSession) -> None:
    await _expect_integrity_error(session, User(preferred_channel=Channel.EMAIL))


async def test_user_email_is_unique(session: AsyncSession) -> None:
    session.add(_user("same@example.com"))
    await session.flush()
    await _expect_integrity_error(session, _user("same@example.com"))


async def test_user_phone_must_be_e164(session: AsyncSession) -> None:
    session.add(User(whatsapp_phone="+972501234567", preferred_channel=Channel.WHATSAPP))
    await session.flush()
    await _expect_integrity_error(
        session, User(whatsapp_phone="050-1234567", preferred_channel=Channel.WHATSAPP)
    )


async def test_delivery_order_needs_an_address(session: AsyncSession) -> None:
    await _expect_integrity_error(
        session, _make_order(_user(), delivery_type=DeliveryType.DELIVERY)
    )


async def test_status_must_match_delivery_type(session: AsyncSession) -> None:
    await _expect_integrity_error(
        session,
        _make_order(
            _user(),
            delivery_type=DeliveryType.DELIVERY,
            shipping_address="רחוב הבלונים 1",
            status=OrderStatus.READY_FOR_PICKUP,
        ),
    )


async def test_store_settings_has_a_single_row(session: AsyncSession) -> None:
    await _expect_integrity_error(
        session,
        StoreSettings(
            id=2,
            flat_shipping_fee=Decimal("10.00"),
            opening_hours={},
            store_name="x",
            store_phone="x",
            store_address="x",
        ),
    )


async def test_seed_runs_twice_without_duplicates(session: AsyncSession) -> None:
    await seed(session)
    await seed(session)

    async def count(model: type[object]) -> int | None:
        return await session.scalar(select(func.count()).select_from(model))

    assert await count(Category) == len(CATEGORY_NAMES)
    assert await count(Product) == len(PRODUCTS)
    assert await count(StoreSettings) == 1

    number_balloon = await session.scalar(select(Product).where(Product.name == "בלון מספר"))
    assert number_balloon is not None
    digits = await session.scalars(
        select(ProductOption.option_value)
        .join(ProductOptionGroup)
        .where(ProductOptionGroup.product_id == number_balloon.id)
        .where(ProductOptionGroup.group_name == "ספרה")
        .where(ProductOptionGroup.is_required.is_(True))
    )
    assert sorted(digits.all()) == [str(d) for d in range(10)]
