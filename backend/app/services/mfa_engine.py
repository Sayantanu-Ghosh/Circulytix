"""
CircuLytix v2 — Material Flow Analysis Engine
NetworkX-based directed graph model with mass-balance validation.
"""
import networkx as nx
import numpy as np
from typing import Dict, List, Any, Tuple


class MFAEngine:
    """Material Flow Analysis engine using NetworkX directed graphs."""

    def build_flow_graph(
        self,
        primary_content: float = 30.0,
        secondary_content: float = 70.0,
        production_efficiency: float = 50.0,
        end_of_life_recycling: float = 70.0,
        transport_distance_km: float = 2000.0,
        functional_unit_kg: float = 1000.0,
    ) -> Dict[str, Any]:
        """
        Build a directed graph representing the material flow lifecycle.

        Nodes: Raw Material → Processing → Product → End of Life → Recycled/Waste
        Edges: Material flows with weights (mass in kg)

        Returns:
            Dict with graph data, mass-balance validation, and circularity metrics
        """
        G = nx.DiGraph()
        fu = functional_unit_kg

        # ---- Define Nodes ----
        nodes = [
            {"id": "raw_material", "label": "Raw Material Extraction", "type": "source", "stage": 1},
            {"id": "secondary_input", "label": "Secondary Material Input", "type": "source", "stage": 1},
            {"id": "transport", "label": "Transportation", "type": "process", "stage": 2},
            {"id": "processing", "label": "Processing & Manufacturing", "type": "process", "stage": 3},
            {"id": "product", "label": "Finished Product", "type": "product", "stage": 4},
            {"id": "use_phase", "label": "Use Phase", "type": "process", "stage": 5},
            {"id": "end_of_life", "label": "End of Life Collection", "type": "process", "stage": 6},
            {"id": "recycling", "label": "Recycling Process", "type": "sink", "stage": 7},
            {"id": "waste", "label": "Waste / Landfill", "type": "sink", "stage": 7},
            {"id": "recovered", "label": "Recovered Material", "type": "output", "stage": 8},
        ]

        for node in nodes:
            G.add_node(node["id"], **node)

        # ---- Compute Flows (mass-balanced) ----
        primary_mass = fu * (primary_content / 100.0)
        secondary_mass = fu * (secondary_content / 100.0)

        # Processing losses based on efficiency
        eff = production_efficiency / 100.0
        processing_input = primary_mass + secondary_mass
        product_output = processing_input * eff
        processing_waste = processing_input * (1 - eff)

        # End of life
        eol_rate = end_of_life_recycling / 100.0
        collected = product_output  # all product enters EoL
        recycled_mass = collected * eol_rate
        final_waste = collected * (1 - eol_rate) + processing_waste

        # Recovery (material that loops back)
        recovery_rate = 0.85  # 85% of recycled material is recoverable
        recovered_mass = recycled_mass * recovery_rate
        recycling_loss = recycled_mass * (1 - recovery_rate)

        # ---- Define Edges (flows) ----
        edges = [
            {"from": "raw_material", "to": "transport", "weight": primary_mass, "label": "Primary material"},
            {"from": "secondary_input", "to": "transport", "weight": secondary_mass, "label": "Secondary material"},
            {"from": "transport", "to": "processing", "weight": processing_input, "label": "Transported material"},
            {"from": "processing", "to": "product", "weight": product_output, "label": "Manufactured product"},
            {"from": "processing", "to": "waste", "weight": processing_waste, "label": "Processing waste"},
            {"from": "product", "to": "use_phase", "weight": product_output, "label": "Product in use"},
            {"from": "use_phase", "to": "end_of_life", "weight": collected, "label": "Post-consumer"},
            {"from": "end_of_life", "to": "recycling", "weight": recycled_mass, "label": "Collected for recycling"},
            {"from": "end_of_life", "to": "waste", "weight": collected * (1 - eol_rate), "label": "Landfill disposal"},
            {"from": "recycling", "to": "recovered", "weight": recovered_mass, "label": "Recovered material"},
            {"from": "recycling", "to": "waste", "weight": recycling_loss, "label": "Recycling losses"},
        ]

        for edge in edges:
            G.add_edge(edge["from"], edge["to"], weight=round(edge["weight"], 3), label=edge["label"])

        # ---- Mass-Balance Validation ----
        validation = self._validate_mass_balance(G, nodes)

        # ---- Circularity Metrics ----
        circularity = self._compute_circularity_metrics(
            primary_mass, secondary_mass, recovered_mass,
            final_waste + recycling_loss, processing_input, product_output
        )

        # ---- Serialize for API response ----
        serialized_nodes = []
        for node_id in G.nodes():
            data = G.nodes[node_id]
            serialized_nodes.append({
                "id": node_id,
                "label": data.get("label", node_id),
                "type": data.get("type", "process"),
                "stage": data.get("stage", 0),
            })

        serialized_edges = []
        for u, v, data in G.edges(data=True):
            serialized_edges.append({
                "source": u,
                "target": v,
                "weight": data.get("weight", 0),
                "label": data.get("label", ""),
            })

        return {
            "nodes": serialized_nodes,
            "edges": serialized_edges,
            "mass_balance": validation,
            "circularity_metrics": circularity,
            "summary": {
                "total_input_kg": round(processing_input, 3),
                "product_output_kg": round(product_output, 3),
                "total_waste_kg": round(final_waste + recycling_loss, 3),
                "recovered_kg": round(recovered_mass, 3),
                "functional_unit_kg": fu,
            },
        }

    def _validate_mass_balance(self, G: nx.DiGraph, nodes: List[Dict]) -> Dict[str, Any]:
        """
        Validate mass balance at processing nodes (inflows = outflows).
        Source and sink nodes are exempt.
        """
        results = {}
        all_valid = True

        process_nodes = [n for n in nodes if n["type"] == "process"]

        for node_info in process_nodes:
            node_id = node_info["id"]

            # Sum inflows
            inflow = sum(G[u][node_id].get("weight", 0) for u in G.predecessors(node_id))
            # Sum outflows
            outflow = sum(G[node_id][v].get("weight", 0) for v in G.successors(node_id))

            is_balanced = abs(inflow - outflow) < 0.01  # tolerance
            if not is_balanced:
                all_valid = False

            results[node_id] = {
                "inflow_kg": round(inflow, 3),
                "outflow_kg": round(outflow, 3),
                "difference_kg": round(abs(inflow - outflow), 3),
                "balanced": is_balanced,
            }

        return {
            "all_balanced": all_valid,
            "node_results": results,
        }

    def _compute_circularity_metrics(
        self,
        primary_mass: float,
        secondary_mass: float,
        recovered_mass: float,
        total_waste: float,
        total_input: float,
        product_output: float,
    ) -> Dict[str, float]:
        """Compute circularity metrics from flow data."""
        # Material Circularity Indicator (MCI) - simplified
        # MCI = 1 - (linear_flow / total_flow)
        linear_flow = primary_mass  # virgin material
        circular_flow = secondary_mass + recovered_mass
        total_flow = linear_flow + circular_flow

        mci = 1 - (linear_flow / total_flow) if total_flow > 0 else 0

        # Recycled content ratio
        recycled_content = (secondary_mass / total_input * 100) if total_input > 0 else 0

        # Recovery rate
        recovery_rate = (recovered_mass / product_output * 100) if product_output > 0 else 0

        # Waste diversion rate
        waste_diversion = ((total_input - total_waste) / total_input * 100) if total_input > 0 else 0

        # Process efficiency
        process_efficiency = (product_output / total_input * 100) if total_input > 0 else 0

        return {
            "material_circularity_index": round(mci, 4),
            "recycled_content_pct": round(recycled_content, 2),
            "recovery_rate_pct": round(recovery_rate, 2),
            "waste_diversion_pct": round(waste_diversion, 2),
            "process_efficiency_pct": round(process_efficiency, 2),
        }


# Singleton
mfa_engine = MFAEngine()
