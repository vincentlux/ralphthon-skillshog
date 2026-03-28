from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from seed.seed_db import seed_all

router = APIRouter(tags=["admin"])


@router.post("/seed")
async def trigger_seed(db: AsyncSession = Depends(get_db)):
    counts = await seed_all(db)
    return {"status": "ok", "seeded": counts}
