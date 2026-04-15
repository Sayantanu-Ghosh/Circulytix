"use client";
import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/context/AuthContext";
import Sidebar from "@/components/Sidebar";
import { scenariosAPI, ScenarioInput } from "@/lib/api";

const defaultScenario = (): ScenarioInput => ({
  name: "",
  primary_content: 50,
  secondary_content: 50,
  transport_distance_km: 2000,
  production_efficiency: 60,
  end_of_life_recycling: 70,
  functional_unit_kg: 1000,
});

export default function ScenariosPage() {
  const { user, isLoading } = useAuth();
  const router = useRouter();
  const [scenarios, setScenarios] = useState<ScenarioInput[]>([
    { ...defaultScenario(), name: "High Recycled Content", primary_content: 20, secondary_content: 80, end_of_life_recycling: 85 },
    { ...defaultScenario(), name: "Traditional Primary", primary_content: 90, secondary_content: 10, end_of_life_recycling: 30 },
    { ...defaultScenario(), name: "Balanced Mix", primary_content: 50, secondary_content: 50, end_of_life_recycling: 60 },
  ]);
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!isLoading && !user) router.replace("/auth/login");
  }, [user, isLoading, router]);

  const updateScenario = (idx: number, key: string, val: any) => {
    const updated = [...scenarios];
    (updated[idx] as any)[key] = typeof val === "string" ? val : Number(val);
    if (key === "primary_content") updated[idx].secondary_content = 100 - Number(val);
    if (key === "secondary_content") updated[idx].primary_content = 100 - Number(val);
    setScenarios(updated);
  };

  const addScenario = () => setScenarios([...scenarios, { ...defaultScenario(), name: `Scenario ${scenarios.length + 1}` }]);
  const removeScenario = (idx: number) => {
    if (scenarios.length <= 2) return;
    setScenarios(scenarios.filter((_, i) => i !== idx));
  };

  const handleCompare = async () => {
    setLoading(true);
    setError("");
    try {
      const res = await scenariosAPI.compare(scenarios);
      setResult(res.data);
    } catch (err: any) {
      setError(err.response?.data?.detail || "Comparison failed");
    } finally {
      setLoading(false);
    }
  };

  if (isLoading || !user) return null;

  const colors = ["#06b6d4", "#8b5cf6", "#f59e0b", "#f43f5e", "#10b981"];

  return (
    <div style={{ display: "flex", minHeight: "100vh" }}>
      <Sidebar />
      <main style={{ flex: 1, marginLeft: 240, padding: "32px 40px" }}>
        <header style={{ marginBottom: 32 }}>
          <h1 style={{ fontSize: 28, fontWeight: 700, margin: 0 }}>
            <span className="gradient-text">Scenario Comparison</span>
          </h1>
          <p style={{ color: "var(--text-muted)", fontSize: 14, marginTop: 4 }}>
            Compare multiple material configurations using TOPSIS multi-criteria analysis
          </p>
        </header>

        {/* Scenario Cards */}
        <div style={{ display: "grid", gridTemplateColumns: `repeat(${Math.min(scenarios.length, 3)}, 1fr)`, gap: 16, marginBottom: 24 }}>
          {scenarios.map((s, i) => (
            <div key={i} className="glass-card animate-fade-in" style={{ borderTop: `3px solid ${colors[i % colors.length]}` }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
                <input
                  value={s.name}
                  onChange={(e) => updateScenario(i, "name", e.target.value)}
                  className="input-field"
                  style={{ background: "transparent", border: "none", fontSize: 15, fontWeight: 600, padding: 0, color: colors[i % colors.length] }}
                  placeholder="Scenario name..."
                />
                {scenarios.length > 2 && (
                  <button onClick={() => removeScenario(i)} style={{ background: "none", border: "none", color: "#f43f5e", cursor: "pointer", fontSize: 18 }}>×</button>
                )}
              </div>
              {[
                { key: "secondary_content", label: "Recycled %", max: 100 },
                { key: "production_efficiency", label: "Efficiency %", max: 100 },
                { key: "end_of_life_recycling", label: "EoL Recycling %", max: 100 },
                { key: "transport_distance_km", label: "Transport (km)", max: 10000 },
              ].map((p) => (
                <div key={p.key} style={{ marginBottom: 12 }}>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12 }}>
                    <span style={{ color: "var(--text-muted)" }}>{p.label}</span>
                    <span style={{ color: "var(--text-primary)", fontWeight: 500 }}>{(s as any)[p.key]}</span>
                  </div>
                  <input
                    type="range" min={0} max={p.max}
                    step={p.key === "transport_distance_km" ? 100 : 1}
                    value={(s as any)[p.key]}
                    onChange={(e) => updateScenario(i, p.key, e.target.value)}
                    style={{ accentColor: colors[i % colors.length] }}
                  />
                </div>
              ))}
            </div>
          ))}
        </div>

        <div style={{ display: "flex", gap: 12, marginBottom: 32 }}>
          <button onClick={addScenario} className="btn-secondary">+ Add Scenario</button>
          <button onClick={handleCompare} className="btn-primary" disabled={loading}>
            {loading ? "⏳ Analyzing..." : "🔬 Compare Scenarios (TOPSIS)"}
          </button>
        </div>

        {error && <div style={{ color: "#f43f5e", marginBottom: 16, fontSize: 13 }}>{error}</div>}

        {/* Results */}
        {result && (
          <div className="animate-fade-in">
            {/* Rankings */}
            <div className="glass-card" style={{ marginBottom: 24 }}>
              <h3 style={{ fontSize: 16, fontWeight: 600, marginBottom: 16 }}>🏆 TOPSIS Rankings</h3>
              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                {result.rankings.map((r: any) => (
                  <div key={r.name} style={{
                    display: "flex", alignItems: "center", gap: 16,
                    padding: "14px 20px", borderRadius: 10,
                    background: r.rank === 1 ? "rgba(16,185,129,0.08)" : "rgba(255,255,255,0.03)",
                    border: r.rank === 1 ? "1px solid rgba(16,185,129,0.2)" : "1px solid rgba(255,255,255,0.05)",
                  }}>
                    <div style={{
                      width: 32, height: 32, borderRadius: 8, display: "flex",
                      alignItems: "center", justifyContent: "center", fontWeight: 700, fontSize: 14,
                      background: r.rank === 1 ? "rgba(16,185,129,0.2)" : "rgba(255,255,255,0.05)",
                      color: r.rank === 1 ? "#10b981" : "var(--text-muted)",
                    }}>
                      #{r.rank}
                    </div>
                    <div style={{ flex: 1 }}>
                      <div style={{ fontWeight: 600, fontSize: 14, color: r.rank === 1 ? "#10b981" : "var(--text-primary)" }}>
                        {r.name} {r.rank === 1 ? "🏆" : ""}
                      </div>
                    </div>
                    <div style={{
                      fontSize: 20, fontWeight: 700,
                      color: r.rank === 1 ? "#10b981" : "var(--text-secondary)",
                    }}>
                      {(r.topsis_score * 100).toFixed(1)}
                    </div>
                    <div style={{ fontSize: 11, color: "var(--text-muted)" }}>score</div>
                    {/* Mini radar */}
                    <div style={{ display: "flex", gap: 8 }}>
                      {Object.entries(r.raw_metrics || {}).map(([k, v]) => (
                        <div key={k} style={{ textAlign: "center" }}>
                          <div style={{ fontSize: 10, color: "var(--text-muted)" }}>{k}</div>
                          <div style={{ fontSize: 12, fontWeight: 500 }}>{typeof v === "number" ? v.toFixed(1) : String(v)}</div>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Summary */}
            <div className="glass-card">
              <h3 style={{ fontSize: 14, fontWeight: 600, marginBottom: 8 }}>📋 Analysis Summary</h3>
              <p style={{ color: "var(--text-secondary)", fontSize: 13, lineHeight: 1.6 }}>{result.analysis_summary}</p>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
