"""Developer Header
HE: נקודות קצה ציבוריות לקטלוג: רשימת הקטגוריות המוצגות לפי סדר התצוגה, לתפריט ולגריד בעמוד הבית.
HE: GET /api/categories; משמש את התפריט ועמוד הבית בצד הלקוח, ויורחב בחיפוש ובמוצרים במשימה 7.
EN: Public catalog endpoints: the visible categories in display order, for the menu and the home
EN: page grid. GET /api/categories; used by the client menu and home page, and extended with
EN: products and search in Task 7.
"""

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select

from app.api.deps import SessionDep
from app.models.catalog import Category

router = APIRouter(prefix="/api", tags=["catalog"])


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    image_url: str | None


@router.get("/categories")
async def list_categories(session: SessionDep) -> list[CategoryOut]:
    rows = await session.scalars(
        select(Category)
        .where(Category.is_visible.is_(True))
        .order_by(Category.display_order, Category.id)
    )
    return [CategoryOut.model_validate(row) for row in rows]
