"""Developer Header
HE: בדיקות לפונקציית המחיר: מחיר בסיס, תוספות של אפשרויות חובה ורשות, בחירה חסרה או כפולה, אפשרות של
HE: מוצר אחר, כיתוב אישי (מגבלת מילים, רווחים, מוצר בלי כיתוב), מוצר שאזל ומחיר "החל מ".
HE: בודקות את app/domain/pricing.py בלי מסד נתונים; אין נקודות קצה.
EN: Tests for the pricing function: base price, required and optional option deltas, a missing or
EN: doubled choice, an option of another product, custom text (word limit, whitespace, products
EN: without text), out-of-stock products and the "from" price. Tests app/domain/pricing.py with no
EN: database; no endpoints.
"""

from decimal import Decimal

import pytest

from app.domain.pricing import (
    MAX_QUANTITY,
    PricingError,
    PricingErrorCode,
    count_words,
    from_price,
    line_total,
    normalize_custom_text,
    price_line,
)
from app.models.catalog import Product, ProductOption, ProductOptionGroup


def group(
    group_id: int, name: str, required: bool, options: list[tuple[int, str, str]]
) -> ProductOptionGroup:
    return ProductOptionGroup(
        id=group_id,
        group_name=name,
        is_required=required,
        display_order=group_id,
        options=[
            ProductOption(id=oid, option_value=value, price_delta=Decimal(delta), display_order=i)
            for i, (oid, value, delta) in enumerate(options)
        ],
    )


def product(
    base: str = "10.00",
    groups: list[ProductOptionGroup] | None = None,
    max_text_words: int | None = None,
    in_stock: bool = True,
) -> Product:
    return Product(
        id=1,
        name="בלון",
        base_price=Decimal(base),
        in_stock=in_stock,
        allows_custom_text=max_text_words is not None,
        max_text_words=max_text_words,
        option_groups=groups or [],
    )


def mailer() -> Product:
    """Size changes the price; font and letter color do not (SPEC 5.2)."""
    return product(
        base="30.00",
        max_text_words=4,
        groups=[
            group(1, "גודל", True, [(11, "45", "0"), (12, "60", "15.00")]),
            group(2, "גופן", True, [(21, "עגול", "0"), (22, "כתב יד", "0")]),
            group(3, "צבע אותיות", True, [(31, "לבן", "0"), (32, "זהב", "0")]),
        ],
    )


def code_of(error: pytest.ExceptionInfo[PricingError]) -> PricingErrorCode:
    return error.value.code


# ----- Price --------------------------------------------------------------------------------


def test_product_without_options_costs_its_base_price() -> None:
    line = price_line(product("45"), [])
    assert line.unit_price == Decimal("45.00")
    assert str(line.unit_price) == "45.00"
    assert line.option_ids == ()
    assert line.custom_text is None


def test_required_and_optional_deltas_are_added() -> None:
    p = product(
        groups=[
            group(1, "גודל", True, [(11, "קטן", "0"), (12, "גדול", "7.50")]),
            group(2, "סרט", False, [(21, "סרט זהב", "2.25")]),
        ]
    )
    assert price_line(p, [12]).unit_price == Decimal("17.50")
    assert price_line(p, [21, 12]).unit_price == Decimal("19.75")
    # Returned ids follow group display order, whatever the request order.
    assert price_line(p, [21, 12]).option_ids == (12, 21)


def test_duplicate_option_ids_count_once() -> None:
    p = product(groups=[group(1, "גודל", True, [(11, "גדול", "5")])])
    assert price_line(p, [11, 11]).unit_price == Decimal("15.00")


def test_number_balloon_digit_color_and_size() -> None:
    p = product(
        base="25.00",
        groups=[
            group(1, "ספרה", True, [(100 + d, str(d), "0") for d in range(10)]),
            group(2, "צבע", True, [(201, "זהב", "0"), (202, "כסף", "0")]),
            group(3, "גודל", True, [(301, "40", "0"), (302, "100", "20.00")]),
        ],
    )
    assert price_line(p, [107, 202, 302]).unit_price == Decimal("45.00")
    with pytest.raises(PricingError) as error:
        price_line(p, [202, 302])
    assert code_of(error) == PricingErrorCode.MISSING_REQUIRED
    assert error.value.group_name == "ספרה"


def test_mailer_only_size_changes_the_price() -> None:
    small = price_line(mailer(), [11, 21, 31], "מזל טוב")
    other_style = price_line(mailer(), [11, 22, 32], "מזל טוב")
    large = price_line(mailer(), [12, 22, 32], "מזל טוב")
    assert small.unit_price == other_style.unit_price == Decimal("30.00")
    assert large.unit_price == Decimal("45.00")


def test_missing_required_group_is_rejected() -> None:
    with pytest.raises(PricingError) as error:
        price_line(mailer(), [11, 21])
    assert code_of(error) == PricingErrorCode.MISSING_REQUIRED
    assert error.value.group_name == "צבע אותיות"


def test_two_options_in_one_group_are_rejected() -> None:
    with pytest.raises(PricingError) as error:
        price_line(mailer(), [11, 12, 21, 31])
    assert code_of(error) == PricingErrorCode.TOO_MANY_IN_GROUP
    assert error.value.group_name == "גודל"


def test_option_of_another_product_is_rejected() -> None:
    with pytest.raises(PricingError) as error:
        price_line(mailer(), [11, 21, 31, 999])
    assert code_of(error) == PricingErrorCode.UNKNOWN_OPTION


def test_out_of_stock_product_cannot_be_priced_for_the_cart() -> None:
    sold_out = product("12", in_stock=False)
    with pytest.raises(PricingError) as error:
        price_line(sold_out, [])
    assert code_of(error) == PricingErrorCode.OUT_OF_STOCK
    assert price_line(sold_out, [], require_in_stock=False).unit_price == Decimal("12.00")


def test_negative_total_is_rejected() -> None:
    p = product("5", groups=[group(1, "הנחה", True, [(11, "x", "-6")])])
    with pytest.raises(PricingError) as error:
        price_line(p, [11])
    assert code_of(error) == PricingErrorCode.NEGATIVE_PRICE


# ----- Custom text --------------------------------------------------------------------------


def test_custom_text_up_to_the_word_limit_is_accepted_and_normalized() -> None:
    line = price_line(mailer(), [11, 21, 31], "  יום\tהולדת \n שמח   נועה ")
    assert line.custom_text == "יום הולדת שמח נועה"
    assert line.unit_price == Decimal("30.00")


def test_custom_text_over_the_word_limit_is_rejected() -> None:
    with pytest.raises(PricingError) as error:
        price_line(mailer(), [11, 21, 31], "יום הולדת שמח נועה היקרה")
    assert code_of(error) == PricingErrorCode.TOO_MANY_WORDS


@pytest.mark.parametrize("text", [None, "", "   ", "\n\t"])
def test_custom_text_is_optional(text: str | None) -> None:
    assert price_line(mailer(), [11, 21, 31], text).custom_text is None


def test_custom_text_on_a_product_without_text_is_rejected() -> None:
    with pytest.raises(PricingError) as error:
        price_line(product("8"), [], "שלום")
    assert code_of(error) == PricingErrorCode.TEXT_NOT_ALLOWED
    # Whitespace only is no text, so it is not an error.
    assert price_line(product("8"), [], "  ").custom_text is None


@pytest.mark.parametrize(
    ("text", "words"),
    [(None, 0), ("", 0), ("  ", 0), ("שלום", 1), ("מזל  טוב", 2), (" a\tb\nc d ", 4)],
)
def test_count_words(text: str | None, words: int) -> None:
    assert count_words(text) == words


def test_normalize_custom_text() -> None:
    assert normalize_custom_text("  א \t ב  ") == "א ב"
    assert normalize_custom_text(" \n ") is None


def test_line_total_multiplies_the_unit_price() -> None:
    assert line_total(Decimal("12.50"), 3) == Decimal("37.50")
    for quantity in (0, MAX_QUANTITY + 1):
        with pytest.raises(ValueError):
            line_total(Decimal("1"), quantity)


# ----- "From" price -------------------------------------------------------------------------


def test_from_price_adds_the_cheapest_option_of_required_groups_only() -> None:
    p = product(
        base="10.00",
        groups=[
            group(1, "גודל", True, [(11, "גדול", "8"), (12, "קטן", "3")]),
            group(2, "סרט", False, [(21, "סרט", "5")]),
            group(3, "ריק", True, []),
        ],
    )
    assert from_price(p) == Decimal("13.00")
    assert from_price(product("7")) == Decimal("7.00")
