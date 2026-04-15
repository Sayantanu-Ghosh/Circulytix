"use client";
import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/context/AuthContext";
import Sidebar from "@/components/Sidebar";
import { predictAPI, simulateAPI, mfaAPI } from "@/lib/api";

export default function DashboardPage() {
  const { user, isLoading } = useAuth();
  const router = useRouter();

  const [inputs, setInputs] = useState({
    primary_content: 30,
    secondary_content: 70,
    transport_distance_km: 2000,
    production_efficiency: 55,
    end_of_life_recycling: 70,
  });
  const [fu, setFu] = useState(1000);
  const [result, setResult] = useState<any>(null);
  const [mcResult, setMcResult] = useState<any>(null);
  const [mfaResult, setMfaResult] = useState<any>(null);
  const [predicting, setPredicting] = useState(false);
  const [activeTab, setActiveTab] = useState<"results" | "uncertainty" | "flow">("results");
  const [error, setError] = useState("");

  useEffect(() => {
    if (!isLoading && !user) router.replace("/auth/login");
  }, [user, isLoading, router]);

  const handleSlider = (key: string, val: number) => {
    const updated = { ...inputs, [key]: val };
    if (key === "primary_content") updated.secondary_content = 100 - val;
    if (key === "secondary_content") updated.primary_content = 100 - val;
    setInputs(updated);
  };

  const handlePredict = async () => {
    setPredicting(true);
    setError("");
    try {
      const [predRes, mcRes, mfaRes] = await Promise.all([
        predictAPI.predict(inputs, fu),
        simulateAPI.simulate(inputs, fu, 1000, 10).catch(() => null),
        mfaAPI.getGraph(inputs).catch(() => null),
      ]);
      setResult(predRes.data);
      if (mcRes) setMcResult(mcRes.data);
      if (mfaRes) setMfaResult(mfaRes.data);
    } catch (err: any) {
      setError(err.response?.data?.detail || "Prediction failed");
    } finally {
      setPredicting(false);
    }
  };

  if (isLoading || !user) return null;

  const sliders = [
    { key: "primary_content", label: "Primary Content", unit: "%", min: 0, max: 100, color: "#f59e0b" },
    { key: "secondary_content", label: "Secondary (Recycled) Content", unit: "%", min: 0, max: 100, color: "#10b981" },
    { key: "transport_distance_km", label: "Transport Distance", unit: "km", min: 0, max: 10000, color: "#8b5cf6" },
    { key: "production_efficiency", label: "Production Efficiency", unit: "%", min: 0, max: 100, color: "#06b6d4" },
    { key: "end_of_life_recycling", label: "End-of-Life Recycling", unit: "%", min: 0, max: 100, color: "#10b981" },
  ];

  return (
    <div style={{ display: "flex", minHeight: "100vh" }}>
      <Sidebar />
      <main style={{ flex: 1, marginLeft: 240, padding: "32px 40px" }}>
        <header style={{ marginBottom: 32 }}>
          <h1 style={{ fontSize: 28, fontWeight: 700, margin: 0 }}>
            <span className="gradient-text">Prediction Dashboard</span>
          </h1>
          <p style={{ color: "var(--text-muted)", fontSize: 14, marginTop: 4 }}>
            Configure material parameters and run LCI predictions with AI explainability
          </p>
        </header>

        <div style={{ display: "grid", gridTemplateColumns: "380px 1fr", gap: 24 }}>
          {/* Input Panel */}
          <div className="glass-card animate-fade-in">
            <h2 style={{ fontSize: 16, fontWeight: 600, marginBottom: 20, color: "var(--text-primary)" }}>
              ⚙️ Input Parameters
            </h2>
            {sliders.map((s) => (
              <div key={s.key} style={{ marginBottom: 18 }}>
                <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
                  <label className="input-label" style={{ margin: 0 }}>{s.label}</label>
                  <span style={{ fontSize: 14, fontWeight: 600, color: s.color }}>
                    {(inputs as any)[s.key]} {s.unit}
                  </span>
                </div>
                <input
                  type="range"
                  min={s.min}
                  max={s.max}
                  step={s.key === "transport_distance_km" ? 50 : 1}
                  value={(inputs as any)[s.key]}
                  onChange={(e) => handleSlider(s.key, Number(e.target.value))}
                  style={{ accentColor: s.color }}
                />
              </div>
            ))}
            <div style={{ marginBottom: 20 }}>
              <label className="input-label">Functional Unit (kg)</label>
              <input
                type="number"
                className="input-field"
                value={fu}
                onChange={(e) => setFu(Number(e.target.value))}
                min={1}
              />
            </div>
            <button onClick={handlePredict} className="btn-primary" style={{ width: "100%" }} disabled={predicting}>
              {predicting ? "⏳ Analyzing..." : "🔬 Run Prediction"}
            </button>
            {error && (
              <div style={{ marginTop: 12, color: "#f43f5e", fontSize: 13 }}>{error}</div>
            )}
          </div>

          {/* Results Panel */}
          <div>
            {result ? (
              <div className="animate-fade-in">
                {/* Metric Cards */}
                <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 16, marginBottom: 24 }}>
                  <div className="metric-card">
                    <div className="metric-label">Energy</div>
                    <div className="metric-value" style={{ color: "#f59e0b" }}>
                      {result.scaled_to_fu.energy_kwh.toFixed(1)}
                    </div>
                    <div style={{ fontSize: 11, color: "var(--text-muted)" }}>kWh</div>
                  </div>
                  <div className="metric-card">
                    <div className="metric-label">Water</div>
                    <div className="metric-value" style={{ color: "#06b6d4" }}>
                      {result.scaled_to_fu.water_l.toFixed(2)}
                    </div>
                    <div style={{ fontSize: 11, color: "var(--text-muted)" }}>Liters</div>
                  </div>
                  <div className="metric-card">
                    <div className="metric-label">CO₂</div>
                    <div className="metric-value" style={{ color: "#f43f5e" }}>
                      {result.scaled_to_fu.co2_kg.toFixed(1)}
                    </div>
                    <div style={{ fontSize: 11, color: "var(--text-muted)" }}>kg CO₂</div>
                  </div>
                  <div className="metric-card">
                    <div className="metric-label">Circularity</div>
                    <div className="metric-value" style={{ color: "#10b981" }}>
                      {result.material_circularity_pct.toFixed(1)}%
                    </div>
                    <div style={{ fontSize: 11, color: "var(--text-muted)" }}>MCI</div>
                  </div>
                </div>

                {/* Tab Navigation */}
                <div style={{ display: "flex", gap: 8, marginBottom: 16 }}>
                  {[
                    { key: "results", label: "📊 Results & Insights" },
                    { key: "uncertainty", label: "🎲 Uncertainty" },
                    { key: "flow", label: "🔄 Material Flow" },
                  ].map((tab) => (
                    <button
                      key={tab.key}
                      onClick={() => setActiveTab(tab.key as any)}
                      className={activeTab === tab.key ? "btn-primary" : "btn-secondary"}
                      style={{ padding: "8px 16px", fontSize: 13 }}
                    >
                      {tab.label}
                    </button>
                  ))}
                </div>

                {/* Results Tab */}
                {activeTab === "results" && (
                  <div className="glass-card">
                    <h3 style={{ fontSize: 15, fontWeight: 600, marginBottom: 16 }}>🧠 AI Insights</h3>
                    <div style={{
                      background: "rgba(6,182,212,0.08)",
                      border: "1px solid rgba(6,182,212,0.2)",
                      borderRadius: 10, padding: 16, marginBottom: 16,
                    }}>
                      <p style={{ fontSize: 14, color: "var(--accent-cyan)", margin: 0, fontWeight: 500 }}>
                        {result.recommendations?.key_insight}
                      </p>
                    </div>
                    <div style={{
                      background: "rgba(16,185,129,0.08)",
                      border: "1px solid rgba(16,185,129,0.2)",
                      borderRadius: 10, padding: 16, marginBottom: 16,
                    }}>
                      <p style={{ fontSize: 13, color: "var(--accent-emerald)", margin: 0 }}>
                        <strong>Next Steps:</strong> {result.recommendations?.next_step}
                      </p>
                    </div>

                    {/* Baseline Comparison */}
                    {result.baseline_scaled_to_fu && (
                      <div style={{ marginTop: 16 }}>
                        <h4 style={{ fontSize: 14, fontWeight: 500, marginBottom: 12, color: "var(--text-secondary)" }}>
                          📉 vs. Primary-Only Baseline
                        </h4>
                        <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 12 }}>
                          {[
                            { label: "Energy", key: "energy_kwh", color: "#f59e0b", unit: "kWh" },
                            { label: "Water", key: "water_l", color: "#06b6d4", unit: "L" },
                            { label: "CO₂", key: "co2_kg", color: "#f43f5e", unit: "kg" },
                          ].map((m) => {
                            const curr = result.scaled_to_fu[m.key];
                            const base = result.baseline_scaled_to_fu[m.key];
                            const pct = base !== 0 ? ((base - curr) / base * 100) : 0;
                            return (
                              <div key={m.key} style={{
                                background: "rgba(255,255,255,0.03)",
                                borderRadius: 10, padding: 14, textAlign: "center",
                              }}>
                                <div style={{ fontSize: 11, color: "var(--text-muted)" }}>{m.label}</div>
                                <div style={{
                                  fontSize: 20, fontWeight: 700,
                                  color: pct > 0 ? "#10b981" : "#f43f5e",
                                  marginTop: 4,
                                }}>
                                  {pct > 0 ? "↓" : "↑"} {Math.abs(pct).toFixed(1)}%
                                </div>
                              </div>
                            );
                          })}
                        </div>
                      </div>
                    )}

                    {/* SHAP Values */}
                    {result.shap_values && (
                      <div style={{ marginTop: 20 }}>
                        <h4 style={{ fontSize: 14, fontWeight: 500, marginBottom: 12 }}>🔍 Feature Importance (SHAP)</h4>
                        {result.shap_values.feature_names.map((name: string, i: number) => {
                          const val = result.shap_values.shap_values_energy[i];
                          const absVal = Math.abs(val);
                          const maxVal = Math.max(...result.shap_values.shap_values_energy.map(Math.abs));
                          const width = maxVal > 0 ? (absVal / maxVal * 100) : 0;
                          return (
                            <div key={name} style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 8 }}>
                              <div style={{ width: 160, fontSize: 12, color: "var(--text-secondary)" }}>
                                {name.replace(/_/g, " ")}
                              </div>
                              <div style={{ flex: 1, height: 8, background: "rgba(255,255,255,0.05)", borderRadius: 4 }}>
                                <div style={{
                                  width: `${width}%`, height: "100%", borderRadius: 4,
                                  background: val > 0 ? "#f43f5e" : "#10b981",
                                  transition: "width 0.5s ease",
                                }} />
                              </div>
                              <div style={{ width: 60, fontSize: 12, textAlign: "right", color: val > 0 ? "#f43f5e" : "#10b981" }}>
                                {val > 0 ? "+" : ""}{val.toFixed(3)}
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    )}
                  </div>
                )}

                {/* Uncertainty Tab */}
                {activeTab === "uncertainty" && mcResult && (
                  <div className="glass-card">
                    <h3 style={{ fontSize: 15, fontWeight: 600, marginBottom: 16 }}>
                      🎲 Monte Carlo Uncertainty (N={mcResult.n_simulations})
                    </h3>
                    {[
                      { label: "Energy (kWh)", data: mcResult.energy, color: "#f59e0b" },
                      { label: "Water (L)", data: mcResult.water, color: "#06b6d4" },
                      { label: "CO₂ (kg)", data: mcResult.co2, color: "#f43f5e" },
                    ].map((band) => (
                      <div key={band.label} style={{ marginBottom: 20 }}>
                        <div style={{ fontSize: 13, fontWeight: 500, marginBottom: 8, color: band.color }}>
                          {band.label}
                        </div>
                        <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
                          <div style={{ flex: 1 }}>
                            {/* Horizontal box plot visualization */}
                            <div style={{ position: "relative", height: 40, background: "rgba(255,255,255,0.03)", borderRadius: 8 }}>
                              {(() => {
                                const d = band.data;
                                const range = d.p95 - d.p5 || 1;
                                const toPos = (v: number) => ((v - d.p5) / range * 100);
                                return (
                                  <>
                                    {/* P25-P75 box */}
                                    <div style={{
                                      position: "absolute", top: 8, height: 24, borderRadius: 4,
                                      left: `${toPos(d.p25)}%`,
                                      width: `${toPos(d.p75) - toPos(d.p25)}%`,
                                      background: `${band.color}33`,
                                      border: `1px solid ${band.color}66`,
                                    }} />
                                    {/* Median line */}
                                    <div style={{
                                      position: "absolute", top: 4, height: 32, width: 2,
                                      left: `${toPos(d.p50)}%`,
                                      background: band.color,
                                    }} />
                                  </>
                                );
                              })()}
                            </div>
                          </div>
                          <div style={{ width: 140, fontSize: 11, color: "var(--text-muted)" }}>
                            <div>P5: {band.data.p5.toFixed(1)}</div>
                            <div>P50: {band.data.p50.toFixed(1)}</div>
                            <div>P95: {band.data.p95.toFixed(1)}</div>
                          </div>
                        </div>
                      </div>
                    ))}
                    <div style={{
                      background: "rgba(139,92,246,0.08)",
                      border: "1px solid rgba(139,92,246,0.2)",
                      borderRadius: 8, padding: 12, fontSize: 12, color: "var(--text-secondary)",
                    }}>
                      💡 Uncertainty bands show the range of possible outcomes under ±10% input variation.
                      Wider bands indicate higher sensitivity to input changes.
                    </div>
                  </div>
                )}

                {/* Material Flow Tab */}
                {activeTab === "flow" && mfaResult && (
                  <div className="glass-card">
                    <h3 style={{ fontSize: 15, fontWeight: 600, marginBottom: 16 }}>🔄 Material Flow Analysis</h3>

                    {/* Flow diagram */}
                    <div style={{ marginBottom: 20 }}>
                      {mfaResult.edges?.map((edge: any, i: number) => (
                        <div key={i} style={{
                          display: "flex", alignItems: "center", gap: 8,
                          padding: "8px 12px", marginBottom: 4,
                          background: "rgba(255,255,255,0.03)", borderRadius: 8,
                        }}>
                          <span style={{ fontSize: 12, color: "#06b6d4", fontWeight: 500, width: 140 }}>
                            {edge.source.replace(/_/g, " ")}
                          </span>
                          <span style={{ color: "var(--text-muted)" }}>→</span>
                          <span style={{ fontSize: 12, color: "#10b981", fontWeight: 500, width: 140 }}>
                            {edge.target.replace(/_/g, " ")}
                          </span>
                          <div style={{ flex: 1, height: 4, background: "rgba(255,255,255,0.05)", borderRadius: 2 }}>
                            <div style={{
                              height: "100%", borderRadius: 2,
                              width: `${Math.min(100, edge.weight / (mfaResult.summary?.total_input_kg || 1000) * 100)}%`,
                              background: "linear-gradient(90deg, #06b6d4, #10b981)",
                            }} />
                          </div>
                          <span style={{ fontSize: 12, fontWeight: 600, color: "var(--text-primary)", width: 80, textAlign: "right" }}>
                            {edge.weight.toFixed(1)} kg
                          </span>
                        </div>
                      ))}
                    </div>

                    {/* Mass Balance */}
                    <div style={{
                      background: mfaResult.mass_balance?.all_balanced
                        ? "rgba(16,185,129,0.08)" : "rgba(244,63,94,0.08)",
                      border: `1px solid ${mfaResult.mass_balance?.all_balanced
                        ? "rgba(16,185,129,0.2)" : "rgba(244,63,94,0.2)"}`,
                      borderRadius: 8, padding: 12, marginBottom: 16,
                    }}>
                      <span style={{ fontSize: 13, fontWeight: 500, color: mfaResult.mass_balance?.all_balanced ? "#10b981" : "#f43f5e" }}>
                        {mfaResult.mass_balance?.all_balanced ? "✅ Mass balance validated" : "⚠️ Mass balance imbalance detected"}
                      </span>
                    </div>

                    {/* Circularity Metrics */}
                    {mfaResult.circularity_metrics && (
                      <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 12 }}>
                        {Object.entries(mfaResult.circularity_metrics).map(([key, val]) => (
                          <div key={key} style={{ background: "rgba(255,255,255,0.03)", borderRadius: 8, padding: 12, textAlign: "center" }}>
                            <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 4 }}>
                              {key.replace(/_/g, " ").replace("pct", "%")}
                            </div>
                            <div style={{ fontSize: 18, fontWeight: 700, color: "#10b981" }}>
                              {typeof val === "number" ? (val > 1 ? val.toFixed(1) : (val * 100).toFixed(1) + "%") : String(val)}
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            ) : (
              <div className="glass-card" style={{
                display: "flex", flexDirection: "column",
                alignItems: "center", justifyContent: "center",
                minHeight: 400, textAlign: "center",
              }}>
                <div style={{ fontSize: 48, marginBottom: 16 }}>🔬</div>
                <h3 style={{ fontSize: 18, fontWeight: 600, marginBottom: 8 }}>Ready to Analyze</h3>
                <p style={{ color: "var(--text-muted)", fontSize: 14, maxWidth: 360 }}>
                  Configure material parameters on the left and click &quot;Run Prediction&quot; to get
                  AI-powered environmental impact analysis with uncertainty bands.
                </p>
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
