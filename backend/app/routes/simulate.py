"""
CircuLytix v2 — Monte Carlo Simulation Route
"""
from fastapi import APIRouter, HTTPException, Depends
from app.models.scenario import MonteCarloRequest, MonteCarloResponse, UncertaintyBand
from app.services.monte_carlo import monte_carlo_service
from app.core.security import get_current_user

router = APIRouter(prefix="/simulate", tags=["Monte Carlo Simulation"])


@router.post("", response_model=MonteCarloResponse)
async def simulate(request: MonteCarloRequest, current_user: dict = Depends(get_current_user)):
    """Run Monte Carlo uncertainty simulation on prediction inputs."""
    try:
        result = monte_carlo_service.simulate(
            base_inputs=request.inputs,
            functional_unit_kg=request.functional_unit_kg,
            n_simulations=request.n_simulations,
            uncertainty_pct=request.uncertainty_pct,
        )
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Simulation failed: {str(e)}")

    return MonteCarloResponse(
        energy=UncertaintyBand(**result["energy"]),
        water=UncertaintyBand(**result["water"]),
        co2=UncertaintyBand(**result["co2"]),
        n_simulations=result["n_simulations"],
        base_prediction=result["base_prediction"],
        functional_unit_kg=result["functional_unit_kg"],
    )
