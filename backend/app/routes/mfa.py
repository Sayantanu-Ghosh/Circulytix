"""
CircuLytix v2 — Material Flow Analysis Route
"""
from fastapi import APIRouter, HTTPException, Query
from app.services.mfa_engine import mfa_engine

router = APIRouter(prefix="/mfa", tags=["Material Flow Analysis"])


@router.get("/graph")
async def get_flow_graph(
    primary_content: float = Query(30.0, ge=0, le=100),
    secondary_content: float = Query(70.0, ge=0, le=100),
    production_efficiency: float = Query(50.0, ge=0, le=100),
    end_of_life_recycling: float = Query(70.0, ge=0, le=100),
    transport_distance_km: float = Query(2000.0, ge=0),
    functional_unit_kg: float = Query(1000.0, gt=0),
):
    """
    Get material flow graph data with mass-balance validation and circularity metrics.

    Returns nodes, edges (with weights), mass-balance validation results,
    and circularity metrics for visualization.
    """
    try:
        result = mfa_engine.build_flow_graph(
            primary_content=primary_content,
            secondary_content=secondary_content,
            production_efficiency=production_efficiency,
            end_of_life_recycling=end_of_life_recycling,
            transport_distance_km=transport_distance_km,
            functional_unit_kg=functional_unit_kg,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"MFA analysis failed: {str(e)}")

    return result
