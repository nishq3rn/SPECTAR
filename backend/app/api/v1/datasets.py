"""
Project SPECTAR - Dataset Catalog Route Handler
================================================
Exposes registered real-world, test-bench, and synthetic dataset metadata.
"""

from typing import List, Dict, Any
from fastapi import APIRouter, Depends
import aiosqlite
from backend.app.database.connection import get_db

router = APIRouter(tags=["Datasets"])


@router.get("/datasets")
async def list_registered_datasets(db: aiosqlite.Connection = Depends(get_db)) -> Dict[str, Any]:
    """Retrieves all registered datasets cataloged in the database."""
    async with db.execute("SELECT * FROM datasets ORDER BY domain_tier, name") as cursor:
        rows = await cursor.fetchall()
        dataset_list = [dict(row) for row in rows]

    return {
        "total_count": len(dataset_list),
        "datasets": dataset_list
    }
