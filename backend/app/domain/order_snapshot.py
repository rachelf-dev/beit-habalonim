"""Developer Header
HE: בונה שורת פריט הזמנה עם תמונת מצב קשיחה: שם המוצר, האפשרויות שנבחרו ותוספות המחיר מועתקים
HE: כערכים, כך ששינוי קטלוג לא ישנה הזמנה קיימת.
HE: ישמש את יצירת ההזמנה (משימה 8) יחד עם פונקציית המחיר (משימה 7); אין לו נקודות קצה.
EN: Builds an order item line with a rigid snapshot: the product name, selected options and price
EN: deltas are copied as values, so later catalog edits never change a past order. Used by order
EN: creation (Task 8) together with the pricing function (Task 7); no endpoints.
"""

from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal

from app.models.catalog import Product, ProductOption, ProductOptionGroup
from app.models.orders import OrderItem

AGOROT = Decimal("0.01")


class UnknownOptionError(ValueError):
    def __init__(self, option_ids: Sequence[int]) -> None:
        super().__init__(f"Options do not belong to the product: {list(option_ids)}")
        self.option_ids = list(option_ids)


def build_order_item(
    product: Product,
    selected_option_ids: Sequence[int],
    quantity: int,
    unit_price: Decimal,
    custom_text: str | None = None,
) -> OrderItem:
    """Return an OrderItem that copies everything it needs from the catalog.

    `product` must have option_groups and their options loaded. `unit_price` is the
    server-computed price (Task 7 pricing function); it is stored as given.
    """
    options_by_id: dict[int, tuple[ProductOptionGroup, ProductOption]] = {
        option.id: (group, option) for group in product.option_groups for option in group.options
    }
    wanted = list(dict.fromkeys(selected_option_ids))
    unknown = [option_id for option_id in wanted if option_id not in options_by_id]
    if unknown:
        raise UnknownOptionError(unknown)

    chosen = sorted(
        (options_by_id[option_id] for option_id in wanted),
        key=lambda pair: (pair[0].display_order, pair[0].id, pair[1].display_order),
    )
    options_snapshot = [
        {
            "group_name": group.group_name,
            "option_value": option.option_value,
            "price_delta": str(to_agorot(option.price_delta)),
        }
        for group, option in chosen
    ]
    return OrderItem(
        product_id=product.id,
        product_name_snapshot=product.name,
        selected_options_snapshot=options_snapshot,
        custom_text=custom_text,
        quantity=quantity,
        unit_price_snapshot=to_agorot(unit_price),
    )


def to_agorot(amount: Decimal) -> Decimal:
    """Fix an ILS amount to exactly 2 decimal places, so "0" and "0.00" never differ."""
    return amount.quantize(AGOROT, rounding=ROUND_HALF_UP)
