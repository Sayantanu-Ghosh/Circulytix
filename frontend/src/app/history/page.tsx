"use client";
import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/context/AuthContext";
import Sidebar from "@/components/Sidebar";
import { historyAPI } from "@/lib/api";

export default function HistoryPage() {
  const { user, isLoading } = useAuth();
  const router = useRouter();
  const [predictions, setPredictions] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!isLoading && !user) router.replace("/auth/login");
  }, [user, isLoading, router]);

  useEffect(() => {
    if (user) fetchHistory();
  }, [user, page]);

  const fetchHistory = async () => {
    setLoading(true);
    try {
      const res = await historyAPI.list(page, 20);
      setPredictions(res.data.predictions);
      setTotal(res.data.total);
    } catch (err: any) {
      setError(err.response?.data?.detail || "Failed to load history");
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await historyAPI.delete(id);
      setPredictions(predictions.filter((p) => p.id !== id));
      setTotal(total - 1);
    } catch (err: any) {
      setError("Failed to delete");
    }
  };

  if (isLoading || !user) return null;

  const totalPages = Math.ceil(total / 20);

  return (
    <div style={{ display: "flex", minHeight: "100vh" }}>
      <Sidebar />
      <main style={{ flex: 1, marginLeft: 240, padding: "32px 40px" }}>
        <header style={{ marginBottom: 32, display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <div>
            <h1 style={{ fontSize: 28, fontWeight: 700, margin: 0 }}>
              <span className="gradient-text">Prediction History</span>
            </h1>
            <p style={{ color: "var(--text-muted)", fontSize: 14, marginTop: 4 }}>
              {total} prediction{total !== 1 ? "s" : ""} recorded
            </p>
          </div>
        </header>

        {error && <div style={{ color: "#f43f5e", marginBottom: 16 }}>{error}</div>}

        {loading ? (
          <div style={{ display: "flex", justifyContent: "center", padding: 60 }}>
            <div className="spinner" />
          </div>
        ) : predictions.length === 0 ? (
          <div className="glass-card" style={{ textAlign: "center", padding: 60 }}>
            <div style={{ fontSize: 48, marginBottom: 16 }}>📊</div>
            <h3 style={{ fontSize: 18, fontWeight: 600, marginBottom: 8 }}>No predictions yet</h3>
            <p style={{ color: "var(--text-muted)", fontSize: 14 }}>
              Run your first prediction from the Dashboard to see it here.
            </p>
            <button onClick={() => router.push("/dashboard")} className="btn-primary" style={{ marginTop: 16 }}>
              Go to Dashboard
            </button>
          </div>
        ) : (
          <>
            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              {predictions.map((pred, i) => (
                <div key={pred.id} className="glass-card animate-fade-in" style={{
                  display: "grid", gridTemplateColumns: "1fr 1fr 1fr 1fr auto",
                  alignItems: "center", gap: 20, padding: "16px 24px",
                  animationDelay: `${i * 0.05}s`,
                }}>
                  <div>
                    <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 4 }}>Date</div>
                    <div style={{ fontSize: 13, fontWeight: 500 }}>
                      {new Date(pred.created_at).toLocaleDateString("en-US", {
                        month: "short", day: "numeric", hour: "2-digit", minute: "2-digit",
                      })}
                    </div>
                  </div>
                  <div>
                    <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 4 }}>Energy</div>
                    <div style={{ fontSize: 15, fontWeight: 600, color: "#f59e0b" }}>
                      {pred.scaled_to_fu?.energy_kwh?.toFixed(1) || "—"} kWh
                    </div>
                  </div>
                  <div>
                    <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 4 }}>CO₂</div>
                    <div style={{ fontSize: 15, fontWeight: 600, color: "#f43f5e" }}>
                      {pred.scaled_to_fu?.co2_kg?.toFixed(1) || "—"} kg
                    </div>
                  </div>
                  <div>
                    <div style={{ fontSize: 11, color: "var(--text-muted)", marginBottom: 4 }}>Circularity</div>
                    <div style={{ fontSize: 15, fontWeight: 600, color: "#10b981" }}>
                      {pred.material_circularity_pct?.toFixed(1) || "—"}%
                    </div>
                  </div>
                  <button
                    onClick={() => handleDelete(pred.id)}
                    style={{
                      background: "rgba(244,63,94,0.1)", border: "1px solid rgba(244,63,94,0.2)",
                      borderRadius: 8, padding: "6px 12px", color: "#f43f5e",
                      cursor: "pointer", fontSize: 12,
                    }}
                  >
                    Delete
                  </button>
                </div>
              ))}
            </div>

            {/* Pagination */}
            {totalPages > 1 && (
              <div style={{ display: "flex", justifyContent: "center", gap: 8, marginTop: 24 }}>
                <button onClick={() => setPage(Math.max(1, page - 1))} className="btn-secondary" disabled={page === 1}>
                  ← Prev
                </button>
                <span style={{ display: "flex", alignItems: "center", color: "var(--text-muted)", fontSize: 13, padding: "0 16px" }}>
                  Page {page} of {totalPages}
                </span>
                <button onClick={() => setPage(Math.min(totalPages, page + 1))} className="btn-secondary" disabled={page === totalPages}>
                  Next →
                </button>
              </div>
            )}
          </>
        )}
      </main>
    </div>
  );
}
