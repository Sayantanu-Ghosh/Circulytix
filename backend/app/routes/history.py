"""
CircuLytix v2 — History Routes
CRUD operations for prediction history.
"""
from datetime import datetime
from bson import ObjectId
from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Optional
from app.core.security import get_current_user
from app.core.database import get_collection

router = APIRouter(prefix="/history", tags=["History"])


@router.get("")
async def list_predictions(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
):
    """List prediction history for the authenticated user."""
    predictions_col = get_collection("predictions")
    if predictions_col is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    user_id = current_user["id"]
    skip = (page - 1) * per_page

    # Count total
    total = await predictions_col.count_documents({"user_id": user_id})

    # Fetch page
    cursor = predictions_col.find({"user_id": user_id}).sort("created_at", -1).skip(skip).limit(per_page)
    items = []
    async for doc in cursor:
        doc["id"] = str(doc.pop("_id"))
        items.append(doc)

    return {
        "predictions": items,
        "total": total,
        "page": page,
        "per_page": per_page,
    }


@router.get("/{prediction_id}")
async def get_prediction(prediction_id: str, current_user: dict = Depends(get_current_user)):
    """Get a specific prediction by ID."""
    predictions_col = get_collection("predictions")
    if predictions_col is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    try:
        doc = await predictions_col.find_one({
            "_id": ObjectId(prediction_id),
            "user_id": current_user["id"],
        })
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid prediction ID")

    if not doc:
        raise HTTPException(status_code=404, detail="Prediction not found")

    doc["id"] = str(doc.pop("_id"))
    return doc


@router.delete("/{prediction_id}")
async def delete_prediction(prediction_id: str, current_user: dict = Depends(get_current_user)):
    """Delete a prediction from history."""
    predictions_col = get_collection("predictions")
    if predictions_col is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    try:
        result = await predictions_col.delete_one({
            "_id": ObjectId(prediction_id),
            "user_id": current_user["id"],
        })
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid prediction ID")

    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Prediction not found")

    return {"status": "deleted", "prediction_id": prediction_id}
