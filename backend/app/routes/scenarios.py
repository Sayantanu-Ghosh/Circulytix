"""
CircuLytix v2 — Scenario Comparison Route (TOPSIS MCDA)
"""
from fastapi import APIRouter, HTTPException, Depends
from app.models.scenario import ScenarioCompareRequest, ScenarioCompareResponse, ScenarioScore
from app.services.mcda_engine import mcda_engine
from app.services.ml_service import ml_service
from app.core.security import get_current_user

router = APIRouter(prefix="/scenarios", tags=["Scenario Comparison"])


@router.post("/compare", response_model=ScenarioCompareResponse)
async def compare_scenarios(
    request: ScenarioCompareRequest,
    current_user: dict = Depends(get_current_user),
):
    """
    Compare multiple material processing scenarios using TOPSIS algorithm.
    Each scenario is run through the prediction model, then ranked across
    CO₂, energy, water, and circularity criteria.
    """
    if not ml_service.is_loaded:
        raise HTTPException(status_code=503, detail="ML model not loaded")

    # Run predictions for each scenario
    scenario_metrics = []
    for scenario in request.scenarios:
        inputs = {
            "primary_content": scenario.primary_content,
            "secondary_content": scenario.secondary_content,
            "transport_distance_km": scenario.transport_distance_km,
            "production_efficiency": scenario.production_efficiency,
            "end_of_life_recycling": scenario.end_of_life_recycling,
        }

        try:
            result = ml_service.predict(inputs, scenario.functional_unit_kg)
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Prediction failed for scenario '{scenario.name}': {str(e)}",
            )

        scenario_metrics.append({
            "name": scenario.name,
            "co2": result["scaled_to_fu"]["co2_kg"],
            "energy": result["scaled_to_fu"]["energy_kwh"],
            "water": result["scaled_to_fu"]["water_l"],
            "circularity": result["material_circularity_pct"],
        })

    # Run TOPSIS ranking
    try:
        topsis_result = mcda_engine.topsis_rank(
            scenarios=scenario_metrics,
            criteria_weights=request.criteria_weights,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TOPSIS analysis failed: {str(e)}")

    return ScenarioCompareResponse(
        rankings=[ScenarioScore(**r) for r in topsis_result["rankings"]],
        criteria_used=topsis_result["criteria_used"],
        weights=topsis_result["weights"],
        best_scenario=topsis_result["best_scenario"],
        analysis_summary=topsis_result["analysis_summary"],
    )
