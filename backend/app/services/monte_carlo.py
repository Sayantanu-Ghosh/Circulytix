"""
CircuLytix v2 — Monte Carlo Uncertainty Engine
Stochastic simulation for prediction uncertainty quantification.
"""
import numpy as np
from typing import Dict, Any
from app.services.ml_service import ml_service
from app.core.config import settings


class MonteCarloService:
    """Monte Carlo simulation engine for uncertainty propagation."""

    def simulate(
        self,
        base_inputs: Dict[str, float],
        functional_unit_kg: float = 1000.0,
        n_simulations: int = None,
        uncertainty_pct: float = 10.0,
    ) -> Dict[str, Any]:
        """
        Run Monte Carlo simulation by perturbing inputs with Gaussian noise.

        Args:
            base_inputs: Base input parameter values
            functional_unit_kg: Functional unit in kg
            n_simulations: Number of simulations (default from settings)
            uncertainty_pct: Uncertainty range as ±% of input values

        Returns:
            Dict with confidence intervals for each environmental metric
        """
        if not ml_service.is_loaded:
            raise RuntimeError("ML model not loaded")

        n = n_simulations or settings.MONTE_CARLO_SIMULATIONS

        # Define parameter bounds and uncertainties
        param_config = {
            "primary_content": {"min": 0, "max": 100},
            "secondary_content": {"min": 0, "max": 100},
            "transport_distance_km": {"min": 0, "max": 50000},
            "production_efficiency": {"min": 0, "max": 100},
            "end_of_life_recycling": {"min": 0, "max": 100},
        }

        # Get base prediction
        base_result = ml_service.predict(base_inputs, functional_unit_kg)

        # Storage for simulation results
        energy_results = np.zeros(n)
        water_results = np.zeros(n)
        co2_results = np.zeros(n)

        # Run N simulations with perturbed inputs
        sigma_frac = uncertainty_pct / 100.0

        for i in range(n):
            perturbed = {}
            for key, value in base_inputs.items():
                if key in param_config:
                    config = param_config[key]
                    # Gaussian noise with σ = value * sigma_frac
                    noise = np.random.normal(0, max(abs(value) * sigma_frac, 0.01))
                    perturbed_val = value + noise
                    # Clamp to valid bounds
                    perturbed_val = max(config["min"], min(config["max"], perturbed_val))
                    perturbed[key] = perturbed_val
                else:
                    perturbed[key] = value

            # Ensure primary + secondary = 100%
            if "primary_content" in perturbed and "secondary_content" in perturbed:
                total = perturbed["primary_content"] + perturbed["secondary_content"]
                if total > 0:
                    perturbed["primary_content"] = perturbed["primary_content"] / total * 100
                    perturbed["secondary_content"] = perturbed["secondary_content"] / total * 100

            try:
                result = ml_service.predict(perturbed, functional_unit_kg)
                energy_results[i] = result["scaled_to_fu"]["energy_kwh"]
                water_results[i] = result["scaled_to_fu"]["water_l"]
                co2_results[i] = result["scaled_to_fu"]["co2_kg"]
            except Exception:
                # Use base prediction for failed simulations
                energy_results[i] = base_result["scaled_to_fu"]["energy_kwh"]
                water_results[i] = base_result["scaled_to_fu"]["water_l"]
                co2_results[i] = base_result["scaled_to_fu"]["co2_kg"]

        return {
            "energy": self._compute_band(energy_results),
            "water": self._compute_band(water_results),
            "co2": self._compute_band(co2_results),
            "n_simulations": n,
            "base_prediction": base_result["scaled_to_fu"],
            "functional_unit_kg": functional_unit_kg,
        }

    def _compute_band(self, values: np.ndarray) -> Dict[str, float]:
        """Compute confidence interval band from simulation results."""
        return {
            "p5": float(np.percentile(values, 5)),
            "p25": float(np.percentile(values, 25)),
            "p50": float(np.percentile(values, 50)),
            "p75": float(np.percentile(values, 75)),
            "p95": float(np.percentile(values, 95)),
            "mean": float(np.mean(values)),
            "std": float(np.std(values)),
        }


# Singleton
monte_carlo_service = MonteCarloService()
