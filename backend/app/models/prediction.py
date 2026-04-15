"""
CircuLytix v2 — Prediction Pydantic Models
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime


class PredictionInput(BaseModel):
    """Schema for prediction input parameters."""
    primary_content: float = Field(30.0, ge=0, le=100, description="Primary material content (%)")
    secondary_content: float = Field(70.0, ge=0, le=100, description="Secondary/recycled material content (%)")
    transport_distance_km: float = Field(2000.0, ge=0, description="Transport distance (km)")
    production_efficiency: float = Field(50.0, ge=0, le=100, description="Production efficiency (%)")
    end_of_life_recycling: float = Field(70.0, ge=0, le=100, description="End-of-life recycling rate (%)")


class PredictionRequest(BaseModel):
    """Schema for full prediction request."""
    inputs: PredictionInput
    functional_unit_kg: float = Field(1000.0, gt=0, description="Functional unit in kg")


class EnvironmentalMetrics(BaseModel):
    """Schema for environmental impact metrics."""
    energy_kwh: float
    water_l: float
    co2_kg: float


class ShapValues(BaseModel):
    """Schema for SHAP feature importance values."""
    feature_names: List[str]
    shap_values_energy: List[float]
    shap_values_water: List[float]
    shap_values_co2: List[float]
    base_values: Dict[str, float]


class ProvenanceMetadata(BaseModel):
    """Data provenance metadata for tracking prediction lineage."""
    source: str = "circulytix-ml-engine"
    model_version: str = "2.0.0-xgboost"
    confidence: float = Field(0.95, ge=0, le=1)
    timestamp: datetime = Field(default_factory=lambda: datetime.utcnow())
    functional_unit_kg: float = 1000.0
    input_hash: Optional[str] = None


class PredictionResponse(BaseModel):
    """Schema for prediction response with results and metadata."""
    prediction_id: Optional[str] = None
    per_1000kg: EnvironmentalMetrics
    scaled_to_fu: EnvironmentalMetrics
    material_circularity_pct: float
    baseline_per_1000kg: Optional[EnvironmentalMetrics] = None
    baseline_scaled_to_fu: Optional[EnvironmentalMetrics] = None
    shap_values: Optional[ShapValues] = None
    recommendations: Dict[str, str]
    provenance: ProvenanceMetadata
    inputs_used: Dict[str, float]


class PredictionHistoryItem(BaseModel):
    """Schema for a prediction stored in history."""
    id: str
    user_id: str
    inputs: Dict[str, float]
    functional_unit_kg: float
    per_1000kg: EnvironmentalMetrics
    scaled_to_fu: EnvironmentalMetrics
    material_circularity_pct: float
    recommendations: Dict[str, str]
    provenance: ProvenanceMetadata
    created_at: datetime


class PredictionHistoryList(BaseModel):
    """Schema for paginated prediction history."""
    predictions: List[PredictionHistoryItem]
    total: int
    page: int
    per_page: int
