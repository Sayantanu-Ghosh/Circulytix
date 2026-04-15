"""
CircuLytix v2 — ML Service
XGBoost + SHAP inference engine. Falls back to legacy model if XGBoost bundle not found.
"""
import os
import hashlib
import json
import numpy as np
import joblib
from typing import Dict, Tuple, Optional, Any

# Try importing shap and xgboost — optional for graceful degradation
try:
    import shap
    HAS_SHAP = True
except ImportError:
    HAS_SHAP = False

try:
    import xgboost as xgb
    HAS_XGB = True
except ImportError:
    HAS_XGB = False

from app.core.config import settings


class MLService:
    """ML inference service supporting XGBoost+SHAP and legacy HistGradientBoosting."""

    def __init__(self):
        self.bundle = None
        self.stageA_model = None
        self.stageB_model = None
        self.stageA_features = []
        self.stageB_features = []
        self.trained_on_fu = 1000.0
        self.shap_explainer_A = None
        self.shap_explainer_B = None
        self.model_type = "unknown"
        self.metrics = {}
        self._loaded = False

    def load_model(self, path: Optional[str] = None):
        """Load model bundle from disk."""
        model_path = path or settings.MODEL_BUNDLE_PATH

        # Try multiple paths
        search_paths = [
            model_path,
            os.path.join(os.path.dirname(__file__), "model_bundle.joblib"),
            os.path.join(os.path.dirname(__file__), "..", "..", "..", "Circulytix", "lci_model_bundle_two_stage.joblib"),
        ]

        for p in search_paths:
            abs_path = os.path.abspath(p)
            if os.path.exists(abs_path):
                try:
                    self.bundle = joblib.load(abs_path)
                    self.stageA_model = self.bundle.get("stageA_model")
                    self.stageB_model = self.bundle.get("stageB_model")
                    self.stageA_features = self.bundle.get("stageA_features", [])
                    self.stageB_features = self.bundle.get("stageB_features", [])
                    self.trained_on_fu = float(self.bundle.get("trained_on_fu_kg", 1000.0))
                    self.metrics = self.bundle.get("metrics", {})
                    self.model_type = self.bundle.get("model_type", "histgradientboosting")
                    self._loaded = True
                    print(f"[OK] Loaded ML model from: {abs_path}")

                    # Try to initialize SHAP explainers
                    self._init_shap()
                    return True
                except Exception as e:
                    print(f"[WARN] Failed to load model from {abs_path}: {e}")

        print("[WARN] No model bundle found. Prediction endpoints will return errors.")
        return False

    def _init_shap(self):
        """Initialize SHAP explainers if available."""
        if not HAS_SHAP or not self._loaded:
            return

        try:
            # For XGBoost models
            if self.model_type == "xgboost" and HAS_XGB:
                if hasattr(self.stageA_model, 'estimators_'):
                    # MultiOutputRegressor wraps individual models
                    self.shap_explainer_A = [
                        shap.TreeExplainer(est) for est in self.stageA_model.estimators_
                    ]
                self.shap_explainer_B = shap.TreeExplainer(self.stageB_model)
            print("[OK] SHAP explainers initialized")
        except Exception as e:
            print(f"[WARN] Could not initialize SHAP explainers: {e}")

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    def compute_engineered_features(self, inp_raw: Dict[str, float]) -> Dict[str, float]:
        """Compute derived features from raw inputs (matches training pipeline)."""
        inp = dict(inp_raw)

        # Ensure primary + secondary linked
        if "primary_content" in inp and "secondary_content" not in inp:
            inp["secondary_content"] = 100.0 - float(inp.get("primary_content", 0))
        if "secondary_content" in inp and "primary_content" not in inp:
            inp["primary_content"] = 100.0 - float(inp.get("secondary_content", 0))

        # Defaults
        inp.setdefault("primary_content", 0.0)
        inp.setdefault("secondary_content", 100.0)
        inp.setdefault("transport_distance_km", 2000.0)
        inp.setdefault("production_efficiency", 50.0)
        inp.setdefault("end_of_life_recycling", 70.0)

        # Derived features
        inp["recycled_ratio"] = float(inp.get("end_of_life_recycling", 70.0)) / 100.0
        inp["pri_eff"] = float(inp.get("primary_content", 0)) * float(inp.get("production_efficiency", 0)) / 100.0
        inp["log_dist"] = float(np.log1p(float(inp.get("transport_distance_km", 0))))

        # Cast all to float
        for k in list(inp.keys()):
            try:
                inp[k] = float(inp[k])
            except (ValueError, TypeError):
                inp[k] = 0.0

        return inp

    def _build_feature_array(self, feature_list, inputs, pred_energy=None):
        """Build numpy array from feature list and input dict."""
        arr = []
        for f in feature_list:
            if f == "pred_energy":
                arr.append(float(pred_energy) if pred_energy is not None else 0.0)
            else:
                arr.append(float(inputs.get(f, 0.0)))
        return np.array([arr], dtype=float)

    def predict(self, inputs_dict: Dict[str, float], functional_unit_kg: float = 1000.0) -> Dict[str, Any]:
        """Run two-stage prediction and return results."""
        if not self._loaded:
            raise RuntimeError("Model not loaded")

        mapped = self.compute_engineered_features(inputs_dict)

        # Stage A: Energy + Water
        X_A = self._build_feature_array(self.stageA_features, mapped)
        y_A = self.stageA_model.predict(X_A)
        y_A = np.array(y_A).ravel()

        # Handle log1p transform — first output is log1p(energy)
        energy_per1000 = float(np.expm1(y_A[0]))
        water_per1000 = float(y_A[1])

        # Stage B: CO2 (uses predicted energy as feature)
        X_B = self._build_feature_array(self.stageB_features, mapped, pred_energy=energy_per1000)
        y_B = self.stageB_model.predict(X_B)
        co2_per1000 = float(np.expm1(np.array(y_B).ravel()[0]))

        # Scale to functional unit
        scale = functional_unit_kg / self.trained_on_fu
        scaled_energy = energy_per1000 * scale
        scaled_water = water_per1000 * scale
        scaled_co2 = co2_per1000 * scale

        # Material circularity
        s = float(mapped.get("secondary_content", 0.0))
        r = float(mapped.get("recycled_ratio", 0.0))
        circ = max(0.0, min(100.0, s * r))

        # Baseline comparison (100% primary)
        baseline = dict(mapped)
        baseline["primary_content"] = 100.0
        baseline["secondary_content"] = 0.0
        baseline["recycled_ratio"] = 0.0
        baseline_result = None
        try:
            X_bA = self._build_feature_array(self.stageA_features, baseline)
            y_bA = np.array(self.stageA_model.predict(X_bA)).ravel()
            b_energy = float(np.expm1(y_bA[0]))
            b_water = float(y_bA[1])
            X_bB = self._build_feature_array(self.stageB_features, baseline, pred_energy=b_energy)
            b_co2 = float(np.expm1(np.array(self.stageB_model.predict(X_bB)).ravel()[0]))
            baseline_result = {
                "per_1000kg": {"energy_kwh": b_energy, "water_l": b_water, "co2_kg": b_co2},
                "scaled_to_fu": {
                    "energy_kwh": b_energy * scale,
                    "water_l": b_water * scale,
                    "co2_kg": b_co2 * scale,
                },
            }
        except Exception:
            pass

        # SHAP values
        shap_data = self._compute_shap(X_A, X_B)

        # Recommendations
        recommendations = self._generate_recommendations(mapped, scaled_energy, scaled_co2, baseline_result)

        # Input hash for provenance
        input_hash = hashlib.md5(json.dumps(mapped, sort_keys=True).encode()).hexdigest()[:12]

        return {
            "per_1000kg": {"energy_kwh": energy_per1000, "water_l": water_per1000, "co2_kg": co2_per1000},
            "scaled_to_fu": {"energy_kwh": scaled_energy, "water_l": scaled_water, "co2_kg": scaled_co2},
            "material_circularity_pct": round(circ, 3),
            "baseline": baseline_result,
            "shap_values": shap_data,
            "recommendations": recommendations,
            "inputs_used": mapped,
            "input_hash": input_hash,
        }

    def _compute_shap(self, X_A, X_B) -> Optional[Dict]:
        """Compute SHAP values if explainers are available."""
        if not HAS_SHAP or self.shap_explainer_A is None:
            return None

        try:
            # Stage A SHAP
            shap_energy = self.shap_explainer_A[0].shap_values(X_A)[0].tolist()
            shap_water = self.shap_explainer_A[1].shap_values(X_A)[0].tolist()

            # Stage B SHAP
            shap_co2 = self.shap_explainer_B.shap_values(X_B)[0].tolist()

            base_energy = float(self.shap_explainer_A[0].expected_value)
            base_water = float(self.shap_explainer_A[1].expected_value)
            base_co2 = float(self.shap_explainer_B.expected_value)

            return {
                "feature_names": self.stageA_features,
                "shap_values_energy": shap_energy,
                "shap_values_water": shap_water,
                "shap_values_co2": shap_co2[:len(self.stageA_features)],  # Trim to match
                "base_values": {"energy": base_energy, "water": base_water, "co2": base_co2},
            }
        except Exception as e:
            print(f"SHAP computation failed: {e}")
            return None

    def _generate_recommendations(self, mapped, scaled_energy, scaled_co2, baseline) -> Dict[str, str]:
        """Generate actionable recommendations based on prediction results."""
        sec = mapped.get("secondary_content", 0.0)
        eff = mapped.get("production_efficiency", 0.0)
        eol = mapped.get("end_of_life_recycling", 0.0)

        insight = "Circular configuration environmental indicators computed."
        if baseline:
            try:
                b_co2 = baseline["scaled_to_fu"]["co2_kg"]
                b_energy = baseline["scaled_to_fu"]["energy_kwh"]
                if b_co2 > 0:
                    co2_red = round((b_co2 - scaled_co2) / b_co2 * 100, 1)
                    en_red = round((b_energy - scaled_energy) / b_energy * 100, 1) if b_energy > 0 else 0
                    insight = f"Compared to primary-only route: CO₂ reduced by {co2_red}%, energy by {en_red}%."
            except Exception:
                pass

        steps = []
        if sec < 50:
            steps.append("Increase recycled content (secondary feedstock) to boost circularity.")
        elif sec < 80:
            steps.append("Further increasing recycled content will yield additional environmental benefits.")
        if eff < 70:
            steps.append("Improve production efficiency to reduce energy intensity.")
        if eol < 80:
            steps.append("Enhance end-of-life collection and recycling quality.")
        if mapped.get("transport_distance_km", 0) > 3000:
            steps.append("Consider sourcing materials closer to reduce transport emissions.")

        return {
            "key_insight": insight,
            "next_step": " ".join(steps) if steps else "Maintain current circular strategy.",
        }

    def get_model_metadata(self) -> Dict:
        """Return model metadata for /model-info endpoint."""
        return {
            "model_type": self.model_type,
            "is_loaded": self._loaded,
            "trained_on_fu_kg": self.trained_on_fu,
            "stageA_features": self.stageA_features,
            "stageB_features": self.stageB_features,
            "metrics": self.metrics,
            "shap_available": self.shap_explainer_A is not None,
        }


# Singleton instance
ml_service = MLService()
