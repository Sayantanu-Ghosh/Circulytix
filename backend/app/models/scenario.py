"""
CircuLytix v2 — Scenario / MCDA Pydantic Models
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from datetime import datetime


class ScenarioInput(BaseModel):
    """A single scenario with material configuration."""
    name: str = Field(..., description="Scenario name")
    primary_content: float = Field(30.0, ge=0, le=100)
    secondary_content: float = Field(70.0, ge=0, le=100)
    transport_distance_km: float = Field(2000.0, ge=0)
    production_efficiency: float = Field(50.0, ge=0, le=100)
    end_of_life_recycling: float = Field(70.0, ge=0, le=100)
    functional_unit_kg: float = Field(1000.0, gt=0)


class ScenarioCompareRequest(BaseModel):
    """Request to compare multiple scenarios."""
    scenarios: List[ScenarioInput] = Field(..., min_length=2, description="At least 2 scenarios")
    criteria_weights: Optional[Dict[str, float]] = Field(
        None,
        description="Custom weights for criteria (co2, energy, water, circularity). Default: equal weights."
    )


class ScenarioScore(BaseModel):
    """Score for a single scenario."""
    name: str
    rank: int
    topsis_score: float
    normalized_scores: Dict[str, float]
    raw_metrics: Dict[str, float]


class ScenarioCompareResponse(BaseModel):
    """Response with ranked scenarios."""
    rankings: List[ScenarioScore]
    criteria_used: List[str]
    weights: Dict[str, float]
    best_scenario: str
    analysis_summary: str


class MonteCarloRequest(BaseModel):
    """Request for Monte Carlo uncertainty simulation."""
    inputs: Dict[str, float] = Field(..., description="Base input parameters")
    functional_unit_kg: float = Field(1000.0, gt=0)
    n_simulations: int = Field(1000, ge=100, le=10000)
    uncertainty_pct: float = Field(10.0, ge=1, le=50, description="Uncertainty range as ±% of input values")


class UncertaintyBand(BaseModel):
    """Confidence interval band for a metric."""
    p5: float
    p25: float
    p50: float
    p75: float
    p95: float
    mean: float
    std: float


class MonteCarloResponse(BaseModel):
    """Response with uncertainty bands from Monte Carlo simulation."""
    energy: UncertaintyBand
    water: UncertaintyBand
    co2: UncertaintyBand
    n_simulations: int
    base_prediction: Dict[str, float]
    functional_unit_kg: float
