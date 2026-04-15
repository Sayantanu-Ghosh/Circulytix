"""
CircuLytix v2 — Prediction Routes
LCI prediction with SHAP explainability and MongoDB persistence.
"""
import hashlib
import json
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Optional
from app.models.prediction import (
    PredictionRequest, PredictionResponse, EnvironmentalMetrics,
    ProvenanceMetadata, PredictionHistoryItem, PredictionHistoryList,
)
from app.services.ml_service import ml_service
from app.core.security import get_current_user
from app.core.database import get_collection
from app.core.config import settings

router = APIRouter(prefix="/predict", tags=["Predictions"])


@router.post("", response_model=PredictionResponse)
async def predict(request: PredictionRequest, current_user: dict = Depends(get_current_user)):
    """Run LCI prediction with SHAP explainability and save to history."""
    if not ml_service.is_loaded:
        raise HTTPException(status_code=503, detail="ML model not loaded")

    inputs = request.inputs.model_dump()
    fu = request.functional_unit_kg

    try:
        result = ml_service.predict(inputs, fu)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")

    # Build provenance
    provenance = ProvenanceMetadata(
        source="circulytix-ml-engine",
        model_version=f"2.0.0-{ml_service.model_type}",
        confidence=0.95,
        timestamp=datetime.now(timezone.utc),
        functional_unit_kg=fu,
        input_hash=result.get("input_hash"),
    )

    # Build response
    response = PredictionResponse(
        per_1000kg=EnvironmentalMetrics(**result["per_1000kg"]),
        scaled_to_fu=EnvironmentalMetrics(**result["scaled_to_fu"]),
        material_circularity_pct=result["material_circularity_pct"],
        baseline_per_1000kg=EnvironmentalMetrics(**result["baseline"]["per_1000kg"]) if result.get("baseline") else None,
        baseline_scaled_to_fu=EnvironmentalMetrics(**result["baseline"]["scaled_to_fu"]) if result.get("baseline") else None,
        shap_values=result.get("shap_values"),
        recommendations=result["recommendations"],
        provenance=provenance,
        inputs_used=result["inputs_used"],
    )

    # Save to MongoDB
    predictions_col = get_collection("predictions")
    if predictions_col is not None:
        doc = {
            "user_id": current_user["id"],
            "inputs": inputs,
            "functional_unit_kg": fu,
            "per_1000kg": result["per_1000kg"],
            "scaled_to_fu": result["scaled_to_fu"],
            "material_circularity_pct": result["material_circularity_pct"],
            "recommendations": result["recommendations"],
            "provenance": provenance.model_dump(),
            "created_at": datetime.now(timezone.utc),
        }
        insert_result = await predictions_col.insert_one(doc)
        response.prediction_id = str(insert_result.inserted_id)

    return response


@router.get("/model-info")
async def model_info():
    """Get ML model metadata and accuracy metrics."""
    return ml_service.get_model_metadata()
