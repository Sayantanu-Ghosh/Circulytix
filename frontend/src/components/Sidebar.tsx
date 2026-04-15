"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/context/AuthContext";

const navItems = [
  { href: "/dashboard", label: "Dashboard", icon: "⚡" },
  { href: "/scenarios", label: "Scenarios", icon: "🔬" },
  { href: "/history", label: "History", icon: "📊" },
];

export default function Sidebar() {
  const pathname = usePathname();
  const { user, logout } = useAuth();

  return (
    <aside style={{
      width: 240,
      minHeight: "100vh",
      background: "rgba(17, 24, 39, 0.95)",
      backdropFilter: "blur(20px)",
      borderRight: "1px solid rgba(255,255,255,0.08)",
      display: "flex",
      flexDirection: "column",
      padding: "24px 16px",
      position: "fixed",
      left: 0,
      top: 0,
      zIndex: 50,
    }}>
      {/* Logo */}
      <Link href="/dashboard" style={{ textDecoration: "none", marginBottom: 40 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <div style={{
            width: 36, height: 36, borderRadius: 10,
            background: "linear-gradient(135deg, #06b6d4, #8b5cf6)",
            display: "flex", alignItems: "center", justifyContent: "center",
            fontSize: 18,
          }}>♻️</div>
          <div>
            <div style={{ fontSize: 16, fontWeight: 700, color: "#f1f5f9" }}>CircuLytix</div>
            <div style={{ fontSize: 10, color: "#64748b", letterSpacing: 1 }}>v2.0 • AI-LCA</div>
          </div>
        </div>
      </Link>

      {/* Navigation */}
      <nav style={{ flex: 1, display: "flex", flexDirection: "column", gap: 4 }}>
        {navItems.map((item) => (
          <Link
            key={item.href}
            href={item.href}
            className={`nav-link ${pathname === item.href ? "active" : ""}`}
          >
            <span style={{ fontSize: 18 }}>{item.icon}</span>
            <span>{item.label}</span>
          </Link>
        ))}
      </nav>

      {/* User section */}
      <div style={{
        borderTop: "1px solid rgba(255,255,255,0.08)",
        paddingTop: 16,
        marginTop: 16,
      }}>
        {user && (
          <div style={{ marginBottom: 12 }}>
            <div style={{ fontSize: 13, fontWeight: 500, color: "#f1f5f9" }}>
              {user.full_name || user.email}
            </div>
            <div style={{ fontSize: 11, color: "#64748b" }}>{user.email}</div>
          </div>
        )}
        <button
          onClick={logout}
          style={{
            width: "100%",
            padding: "10px 16px",
            background: "rgba(244, 63, 94, 0.1)",
            border: "1px solid rgba(244, 63, 94, 0.2)",
            borderRadius: 8,
            color: "#f43f5e",
            cursor: "pointer",
            fontSize: 13,
            fontWeight: 500,
          }}
        >
          Sign Out
        </button>
      </div>
    </aside>
  );
}
