"""Developer Header
HE: בדיקות לנקודות הקצה של הקטלוג: חיפוש חופשי, סינון לפי קטגוריה ותקציב (מחיר "החל מ"), הסתרת
HE: מוצרים שאזלו ומוצרים בקטגוריה מוסתרת, פרטי מוצר, וחישוב מחיר בשרת עם הודעות שגיאה בעברית.
HE: בודקות את GET /api/products, GET /api/products/{id} ו-POST /api/products/{id}/quote.
EN: Tests for the catalog endpoints: free-text search, category and budget filters (on the "from"
EN: price), hiding out-of-stock products and products of hidden categories, product detail, and
EN: the server-side price quote with Hebrew errors.
EN: Tests GET /api/products, GET /api/products/{id} and POST /api/products/{id}/quote.
"""

from dataclasses import dataclass
from decimal import Decimal

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.catalog import PRODUCT_NOT_FOUND
from app.domain.pricing import MAX_QUANTITY
from app.models.catalog import Category, Product, ProductImage, ProductOption, ProductOptionGroup


@dataclass
class Catalog:
    plain: Category
    hidden: Category
    latex: Product  # 8.00, required size 0/+7 -> from 8.00
    mailer: Product  # 30.00, size 0/+15, custom text up to 4 words -> from 30.00
    hearts: Product  # 15.00 with an image, no options
    sold_out: Product  # 12.00, out of stock
    secret: Product  # in a hidden category
    pricey: Product  # 20.00, required size +5/+9 -> from 25.00


def options(*values: tuple[str, str]) -> list[ProductOption]:
    return [
        ProductOption(option_value=v, price_delta=Decimal(d), display_order=i)
        for i, (v, d) in enumerate(values)
    ]


@pytest.fixture
async def catalog(session: AsyncSession) -> Catalog:
    plain = Category(name="בדיקה קטלוג", display_order=1)
    other = Category(name="בדיקה אחרת", display_order=2)
    hidden = Category(name="בדיקה מוסתרת", display_order=0, is_visible=False)
    latex = Product(
        category=plain,
        name="בלון לטקס חלק",
        description="בלון במילוי הליום",
        base_price=Decimal("8.00"),
        option_groups=[
            ProductOptionGroup(
                group_name="גודל",
                is_required=True,
                display_order=0,
                options=options(("30", "0"), ("45", "7.00")),
            ),
            ProductOptionGroup(
                group_name="סרט",
                is_required=False,
                display_order=1,
                options=options(("סרט זהב", "2.00")),
            ),
        ],
    )
    mailer = Product(
        category=other,
        name="מיילר כיתוב",
        description="כיתוב אישי 100%_מדויק",
        base_price=Decimal("30.00"),
        allows_custom_text=True,
        max_text_words=4,
        option_groups=[
            ProductOptionGroup(
                group_name="גודל",
                is_required=True,
                display_order=0,
                options=options(("45", "0"), ("60", "15.00")),
            ),
            ProductOptionGroup(
                group_name="גופן",
                is_required=True,
                display_order=1,
                options=options(("עגול", "0"), ("כתב יד", "0")),
            ),
        ],
    )
    hearts = Product(
        category=plain,
        name="בלון לב",
        base_price=Decimal("15.00"),
        images=[
            ProductImage(r2_url="https://img.example/heart-2.webp", display_order=2),
            ProductImage(r2_url="https://img.example/heart-1.webp", display_order=1),
        ],
    )
    sold_out = Product(
        category=plain, name="בלון מודפס", base_price=Decimal("12.00"), in_stock=False
    )
    secret = Product(category=hidden, name="בלון סודי", base_price=Decimal("5.00"))
    pricey = Product(
        category=other,
        name="בלון ענק",
        base_price=Decimal("20.00"),
        option_groups=[
            ProductOptionGroup(
                group_name="גודל",
                is_required=True,
                display_order=0,
                options=options(("גדול", "9.00"), ("בינוני", "5.00")),
            )
        ],
    )
    session.add_all([plain, other, hidden, latex, mailer, hearts, sold_out, secret, pricey])
    await session.commit()
    return Catalog(plain, hidden, latex, mailer, hearts, sold_out, secret, pricey)


def option_id(product: Product, group_name: str, value: str) -> int:
    group = next(g for g in product.option_groups if g.group_name == group_name)
    return next(o.id for o in group.options if o.option_value == value)


async def names(client: httpx.AsyncClient, **params: str | int) -> list[str]:
    response = await client.get("/api/products", params=params)
    assert response.status_code == 200, response.text
    return [p["name"] for p in response.json()]


# ----- List, search and filters -------------------------------------------------------------


async def test_list_hides_out_of_stock_and_hidden_categories(
    client: httpx.AsyncClient, catalog: Catalog
) -> None:
    listed = await names(client)
    assert listed == ["בלון לב", "בלון לטקס חלק", "בלון ענק", "מיילר כיתוב"]
    assert "בלון מודפס" not in listed
    assert "בלון סודי" not in listed


async def test_card_shape_with_from_price_and_first_image(
    client: httpx.AsyncClient, catalog: Catalog
) -> None:
    cards = {p["name"]: p for p in (await client.get("/api/products")).json()}
    assert cards["בלון לב"] == {
        "id": catalog.hearts.id,
        "name": "בלון לב",
        "category_id": catalog.plain.id,
        "image_url": "https://img.example/heart-1.webp",
        "from_price": "15.00",
        "in_stock": True,
        "has_options": False,
    }
    assert cards["בלון לטקס חלק"]["has_options"] is True
    assert cards["מיילר כיתוב"]["has_options"] is True
    assert cards["בלון לטקס חלק"]["from_price"] == "8.00"
    assert cards["בלון לטקס חלק"]["image_url"] is None
    assert cards["בלון ענק"]["from_price"] == "25.00"


async def test_search_matches_name_and_description(
    client: httpx.AsyncClient, catalog: Catalog
) -> None:
    assert await names(client, q="לטקס") == ["בלון לטקס חלק"]
    assert await names(client, q="הליום") == ["בלון לטקס חלק"]
    assert await names(client, q="  בלון   לב ") == ["בלון לב"]
    assert await names(client, q="אין כזה") == []
    # A sold-out product is not found by search either.
    assert await names(client, q="מודפס") == []


async def test_search_treats_like_wildcards_as_text(
    client: httpx.AsyncClient, catalog: Catalog
) -> None:
    assert await names(client, q="%") == ["מיילר כיתוב"]
    assert await names(client, q="100%_") == ["מיילר כיתוב"]
    assert await names(client, q="_") == ["מיילר כיתוב"]


async def test_filter_by_category(client: httpx.AsyncClient, catalog: Catalog) -> None:
    assert await names(client, category_id=catalog.plain.id) == ["בלון לב", "בלון לטקס חלק"]
    assert await names(client, category_id=catalog.hidden.id) == []


async def test_filter_by_budget_uses_the_from_price(
    client: httpx.AsyncClient, catalog: Catalog
) -> None:
    assert await names(client, max_price="15") == ["בלון לב", "בלון לטקס חלק"]
    assert await names(client, max_price="24.99") == ["בלון לב", "בלון לטקס חלק"]
    assert await names(client, max_price="25") == ["בלון לב", "בלון לטקס חלק", "בלון ענק"]
    assert await names(client, max_price="7.99") == []


async def test_filters_combine(client: httpx.AsyncClient, catalog: Catalog) -> None:
    assert await names(client, q="בלון", category_id=catalog.plain.id, max_price="10") == [
        "בלון לטקס חלק"
    ]


@pytest.mark.parametrize(
    "params",
    [{"max_price": "-1"}, {"max_price": "abc"}, {"category_id": "0"}, {"q": "א" * 101}],
)
async def test_invalid_filters_are_rejected(
    client: httpx.AsyncClient, catalog: Catalog, params: dict[str, str]
) -> None:
    response = await client.get("/api/products", params=params)
    assert response.status_code == 422


# ----- Detail -------------------------------------------------------------------------------


async def test_product_detail_has_groups_options_and_images(
    client: httpx.AsyncClient, catalog: Catalog
) -> None:
    response = await client.get(f"/api/products/{catalog.mailer.id}")
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "מיילר כיתוב"
    assert body["category_name"] == "בדיקה אחרת"
    assert (body["base_price"], body["from_price"]) == ("30.00", "30.00")
    assert (body["allows_custom_text"], body["max_text_words"]) == (True, 4)
    assert body["in_stock"] is True
    assert [g["name"] for g in body["option_groups"]] == ["גודל", "גופן"]
    size = body["option_groups"][0]
    assert size["is_required"] is True
    assert [(o["value"], o["price_delta"]) for o in size["options"]] == [
        ("45", "0.00"),
        ("60", "15.00"),
    ]

    hearts = (await client.get(f"/api/products/{catalog.hearts.id}")).json()
    assert hearts["images"] == [
        "https://img.example/heart-1.webp",
        "https://img.example/heart-2.webp",
    ]
    assert hearts["option_groups"] == []
    assert hearts["max_text_words"] is None


async def test_out_of_stock_product_page_opens_marked_sold_out(
    client: httpx.AsyncClient, catalog: Catalog
) -> None:
    response = await client.get(f"/api/products/{catalog.sold_out.id}")
    assert response.status_code == 200
    assert response.json()["in_stock"] is False


async def test_missing_or_hidden_product_is_404(
    client: httpx.AsyncClient, catalog: Catalog
) -> None:
    for product_id in (catalog.secret.id, 999_999):
        response = await client.get(f"/api/products/{product_id}")
        assert response.status_code == 404
        assert response.json()["detail"] == PRODUCT_NOT_FOUND


# ----- Quote --------------------------------------------------------------------------------


async def quote(
    client: httpx.AsyncClient, product: Product, option_ids: list[int], text: str | None = None
) -> httpx.Response:
    return await client.post(
        f"/api/products/{product.id}/quote",
        json={"option_ids": option_ids, "custom_text": text},
    )


async def test_quote_returns_the_server_price(client: httpx.AsyncClient, catalog: Catalog) -> None:
    large = option_id(catalog.latex, "גודל", "45")
    ribbon = option_id(catalog.latex, "סרט", "סרט זהב")
    response = await quote(client, catalog.latex, [ribbon, large])
    assert response.status_code == 200
    assert response.json() == {
        "unit_price": "17.00",
        "quantity": 1,
        "line_total": "17.00",
        "option_ids": [large, ribbon],
        "custom_text": None,
    }


async def test_quote_line_total_for_a_quantity(client: httpx.AsyncClient, catalog: Catalog) -> None:
    url = f"/api/products/{catalog.hearts.id}/quote"
    response = await client.post(url, json={"quantity": 3})
    assert (response.json()["unit_price"], response.json()["line_total"]) == ("15.00", "45.00")
    for quantity in (0, MAX_QUANTITY + 1):
        assert (await client.post(url, json={"quantity": quantity})).status_code == 422


async def test_quote_for_a_product_without_options(
    client: httpx.AsyncClient, catalog: Catalog
) -> None:
    response = await client.post(f"/api/products/{catalog.hearts.id}/quote", json={})
    assert response.status_code == 200
    assert response.json()["unit_price"] == "15.00"


async def test_quote_ignores_a_client_price(client: httpx.AsyncClient, catalog: Catalog) -> None:
    response = await client.post(
        f"/api/products/{catalog.hearts.id}/quote", json={"unit_price": "1.00"}
    )
    assert response.json()["unit_price"] == "15.00"


async def test_quote_custom_text(client: httpx.AsyncClient, catalog: Catalog) -> None:
    picks = [option_id(catalog.mailer, "גודל", "60"), option_id(catalog.mailer, "גופן", "עגול")]

    ok = await quote(client, catalog.mailer, picks, "  מזל   טוב ")
    assert ok.status_code == 200
    assert ok.json()["unit_price"] == "45.00"
    assert ok.json()["custom_text"] == "מזל טוב"

    too_long = await quote(client, catalog.mailer, picks, "אחת שתיים שלוש ארבע חמש")
    assert too_long.status_code == 422
    assert too_long.json()["detail"] == "הכיתוב יכול להכיל עד 4 מילים."

    no_text = await quote(client, catalog.latex, [option_id(catalog.latex, "גודל", "30")], "היי")
    assert no_text.status_code == 422
    assert no_text.json()["detail"] == "למוצר הזה אין כיתוב אישי."


async def test_quote_errors_are_in_hebrew(client: httpx.AsyncClient, catalog: Catalog) -> None:
    missing = await quote(client, catalog.latex, [])
    assert missing.status_code == 422
    assert missing.json()["detail"] == "נא לבחור גודל."

    both = [option_id(catalog.latex, "גודל", "30"), option_id(catalog.latex, "גודל", "45")]
    doubled = await quote(client, catalog.latex, both)
    assert doubled.json()["detail"] == "אפשר לבחור אפשרות אחת בלבד עבור גודל."

    foreign = await quote(client, catalog.latex, [option_id(catalog.mailer, "גודל", "45")])
    assert foreign.status_code == 422
    assert "כבר לא זמינה" in foreign.json()["detail"]


async def test_out_of_stock_product_cannot_be_quoted(
    client: httpx.AsyncClient, catalog: Catalog
) -> None:
    response = await quote(client, catalog.sold_out, [])
    assert response.status_code == 422
    assert response.json()["detail"] == "המוצר אזל מהמלאי כרגע."


async def test_hidden_product_cannot_be_quoted(client: httpx.AsyncClient, catalog: Catalog) -> None:
    response = await quote(client, catalog.secret, [])
    assert response.status_code == 404
