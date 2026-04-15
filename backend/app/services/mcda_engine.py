"""
CircuLytix v2 — MCDA Engine
TOPSIS (Technique for Order of Preference by Similarity to Ideal Solution)
for multi-criteria decision analysis of material processing scenarios.
"""
import numpy as np
from typing import Dict, List, Any


class MCDAEngine:
    """Multi-Criteria Decision Analysis engine implementing TOPSIS."""

    # Default criteria configuration
    DEFAULT_CRITERIA = {
        "co2": {"direction": "minimize", "weight": 0.25},
        "energy": {"direction": "minimize", "weight": 0.25},
        "water": {"direction": "minimize", "weight": 0.25},
        "circularity": {"direction": "maximize", "weight": 0.25},
    }

    def topsis_rank(
        self,
        scenarios: List[Dict[str, Any]],
        criteria_weights: Dict[str, float] = None,
    ) -> Dict[str, Any]:
        """
        Rank scenarios using TOPSIS algorithm.

        Args:
            scenarios: List of scenario dicts with 'name' and metric values
            criteria_weights: Optional custom weights (must sum to 1)

        Returns:
            Dict with ranked scenarios, scores, and analysis summary
        """
        if len(scenarios) < 2:
            raise ValueError("At least 2 scenarios required for comparison")

        # Determine criteria and weights
        criteria = list(self.DEFAULT_CRITERIA.keys())
        weights = {}
        directions = {}

        for c in criteria:
            default = self.DEFAULT_CRITERIA[c]
            directions[c] = default["direction"]
            if criteria_weights and c in criteria_weights:
                weights[c] = criteria_weights[c]
            else:
                weights[c] = default["weight"]

        # Normalize weights to sum to 1
        w_sum = sum(weights.values())
        weights = {k: v / w_sum for k, v in weights.items()}

        # Build decision matrix
        n = len(scenarios)
        m = len(criteria)
        matrix = np.zeros((n, m))

        for i, scenario in enumerate(scenarios):
            for j, criterion in enumerate(criteria):
                matrix[i, j] = scenario.get(criterion, 0)

        # Step 1: Normalize the decision matrix
        norm_matrix = np.zeros_like(matrix)
        for j in range(m):
            col_norm = np.sqrt(np.sum(matrix[:, j] ** 2))
            if col_norm > 0:
                norm_matrix[:, j] = matrix[:, j] / col_norm
            else:
                norm_matrix[:, j] = 0

        # Step 2: Apply weights
        weight_vector = np.array([weights[c] for c in criteria])
        weighted_matrix = norm_matrix * weight_vector

        # Step 3: Determine ideal and anti-ideal solutions
        ideal = np.zeros(m)
        anti_ideal = np.zeros(m)

        for j, criterion in enumerate(criteria):
            if directions[criterion] == "maximize":
                ideal[j] = np.max(weighted_matrix[:, j])
                anti_ideal[j] = np.min(weighted_matrix[:, j])
            else:
                ideal[j] = np.min(weighted_matrix[:, j])
                anti_ideal[j] = np.max(weighted_matrix[:, j])

        # Step 4: Distance to ideal and anti-ideal
        dist_ideal = np.sqrt(np.sum((weighted_matrix - ideal) ** 2, axis=1))
        dist_anti_ideal = np.sqrt(np.sum((weighted_matrix - anti_ideal) ** 2, axis=1))

        # Step 5: Compute TOPSIS score (closeness coefficient)
        scores = np.zeros(n)
        for i in range(n):
            denom = dist_ideal[i] + dist_anti_ideal[i]
            scores[i] = dist_anti_ideal[i] / denom if denom > 0 else 0

        # Build rankings
        ranked_indices = np.argsort(-scores)  # Descending
        rankings = []

        for rank_pos, idx in enumerate(ranked_indices):
            scenario = scenarios[idx]
            normalized_scores = {}
            for j, criterion in enumerate(criteria):
                normalized_scores[criterion] = round(float(norm_matrix[idx, j]), 4)

            raw_metrics = {}
            for criterion in criteria:
                raw_metrics[criterion] = scenario.get(criterion, 0)

            rankings.append({
                "name": scenario["name"],
                "rank": rank_pos + 1,
                "topsis_score": round(float(scores[idx]), 4),
                "normalized_scores": normalized_scores,
                "raw_metrics": raw_metrics,
            })

        best = rankings[0]["name"]

        # Generate analysis summary
        summary = self._generate_summary(rankings, criteria, weights)

        return {
            "rankings": rankings,
            "criteria_used": criteria,
            "weights": weights,
            "best_scenario": best,
            "analysis_summary": summary,
        }

    def _generate_summary(
        self,
        rankings: List[Dict],
        criteria: List[str],
        weights: Dict[str, float],
    ) -> str:
        """Generate human-readable analysis summary."""
        best = rankings[0]
        worst = rankings[-1]

        parts = [
            f"TOPSIS analysis ranked {len(rankings)} scenarios.",
            f"Best: '{best['name']}' (score: {best['topsis_score']:.3f}).",
            f"Worst: '{worst['name']}' (score: {worst['topsis_score']:.3f}).",
        ]

        # Check if scores are close (no clear winner)
        score_range = best["topsis_score"] - worst["topsis_score"]
        if score_range < 0.1:
            parts.append("Scores are close — consider refining criteria weights for clearer differentiation.")

        # Identify dominant criterion
        max_weight_criterion = max(weights, key=weights.get)
        parts.append(f"Most influential criterion: {max_weight_criterion} (weight: {weights[max_weight_criterion]:.2f}).")

        return " ".join(parts)


# Singleton
mcda_engine = MCDAEngine()
