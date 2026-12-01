"""Developer Header
HE: פונקציית המחיר היחידה במערכת: מחיר יחידה = מחיר בסיס + תוספות המחיר של האפשרויות שנבחרו, אחרי
HE: בדיקת הבחירה (קבוצות חובה, אפשרות אחת לקבוצה) ובדיקת הכיתוב האישי (מספר מילים מרבי).
HE: משמשת את POST /api/products/{id}/quote (משימה 7) ואת העגלה וההזמנות (משימה 8).
EN: The one pricing function: unit price = base price + the price deltas of the selected options,
EN: after checking the selection (required groups, one option per group) and the custom text (word
EN: limit). Used by POST /api/products/{id}/quote (Task 7) and the cart and orders (Task 8).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

from app.domain.order_snapshot import to_agorot
from app.models.catalog import Product, ProductOption, ProductOptionGroup


class PricingErrorCode(StrEnum):
    OUT_OF_STOCK = "out_of_stock"
    UNKNOWN_OPTION = "unknown_option"
    MISSING_REQUIRED = "missing_required"
    TOO_MANY_IN_GROUP = "too_many_in_group"
    TEXT_NOT_ALLOWED = "text_not_allowed"
    TOO_MANY_WORDS = "too_many_words"
    NEGATIVE_PRICE = "negative_price"


class PricingError(ValueError):
    def __init__(self, code: PricingErrorCode, group_name: str | None = None) -> None:
        super().__init__(code.value if group_name is None else f"{code.value}: {group_name}")
        self.code = code
        self.group_name = group_name


@dataclass(frozen=True)
class PricedLine:
    unit_price: Decimal
    option_ids: tuple[int, ...]  # Deduplicated, in group display order.
    custom_text: str | None  # Whitespace-normalized; None when empty or not given.


def normalize_custom_text(text: str | None) -> str | None:
    """Collapse every run of whitespace to one space; empty text counts as no text.

    The client applies the same rule (frontend/src/lib/customText.ts).
    """
    if text is None:
        return None
    normalized = " ".join(text.split())
    return normalized or None


def count_words(text: str | None) -> int:
    normalized = normalize_custom_text(text)
    return 0 if normalized is None else len(normalized.split(" "))


MAX_QUANTITY = 99  # Per cart line; a sanity bound, the cart and orders use the same limit.


def line_total(unit_price: Decimal, quantity: int) -> Decimal:
    if not 1 <= quantity <= MAX_QUANTITY:
        raise ValueError(f"quantity must be between 1 and {MAX_QUANTITY}")
    return to_agorot(unit_price * quantity)


def from_price(product: Product) -> Decimal:
    """The lowest price a customer can pay: base price + the cheapest option of each required
    group. Shown on cards and used by the budget filter (SQL twin in app/api/catalog.py)."""
    total = product.base_price
    for group in product.option_groups:
        if group.is_required and group.options:
            total += min(option.price_delta for option in group.options)
    return to_agorot(total)


def price_line(
    product: Product,
    option_ids: Sequence[int],
    custom_text: str | None = None,
    *,
    require_in_stock: bool = True,
) -> PricedLine:
    """Validate a selection for one product and compute its unit price on the server.

    `product` must have option_groups and their options loaded. Raises PricingError.
    """
    if require_in_stock and not product.in_stock:
        raise PricingError(PricingErrorCode.OUT_OF_STOCK)

    options_by_id: dict[int, tuple[ProductOptionGroup, ProductOption]] = {
        option.id: (group, option) for group in product.option_groups for option in group.options
    }
    wanted = list(dict.fromkeys(option_ids))
    if any(option_id not in options_by_id for option_id in wanted):
        raise PricingError(PricingErrorCode.UNKNOWN_OPTION)

    chosen_by_group: dict[int, list[ProductOption]] = {}
    for option_id in wanted:
        group, option = options_by_id[option_id]
        chosen_by_group.setdefault(group.id, []).append(option)

    ordered_ids: list[int] = []
    total = product.base_price
    for group in product.option_groups:
        chosen = chosen_by_group.get(group.id, [])
        if len(chosen) > 1:
            raise PricingError(PricingErrorCode.TOO_MANY_IN_GROUP, group.group_name)
        if group.is_required and not chosen:
            raise PricingError(PricingErrorCode.MISSING_REQUIRED, group.group_name)
        for option in chosen:
            total += option.price_delta
            ordered_ids.append(option.id)

    text = normalize_custom_text(custom_text)
    if text is not None:
        if not product.allows_custom_text or product.max_text_words is None:
            raise PricingError(PricingErrorCode.TEXT_NOT_ALLOWED)
        if count_words(text) > product.max_text_words:
            raise PricingError(PricingErrorCode.TOO_MANY_WORDS)

    if total < 0:
        raise PricingError(PricingErrorCode.NEGATIVE_PRICE)
    return PricedLine(unit_price=to_agorot(total), option_ids=tuple(ordered_ids), custom_text=text)
