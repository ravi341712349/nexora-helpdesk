import React, { useCallback, useEffect, useState } from "react";
import { AppShell } from "../../components/layout/AppShell.jsx";
import { ErrorState, LoadingState } from "../../components/feedback/States.jsx";
import { adminApi } from "../../services/endpoints.js";
import { formatLabel } from "../../utils/format.js";

function BreakdownCard({ title, rows, labelKey }) {
  const max = Math.max(...rows.map((r) => r.count), 1);
  return (
    <section className="card">
      <div className="card-header">
        <h2 className="card-title">{title}</h2>
      </div>
      <div className="card-body">
        <div className="bar-list">
          {rows.map((row) => (
            <div key={row[labelKey]} className="bar-row">
              <div className="bar-label-row">
                <span>{labelKey === "category_name" ? row[labelKey] : formatLabel(row[labelKey])}</span>
                <span className="mono">{row.count}</span>
              </div>
              <div className="bar-track">
                <div
                  className="bar-fill"
                  style={{ width: `${(row.count / max) * 100}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

export function AdminAnalyticsPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await adminApi.analytics();
      setData(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  const maxVolume = data
    ? Math.max(
        ...data.volume_last_14_days.flatMap((d) => [d.created, d.resolved]),
        1
      )
    : 1;

  return (
    <AppShell title="Analytics">
      <div className="page-header">
        <div>
          <h1>Resolution Analytics</h1>
          <p>Computed directly from PostgreSQL ticket records and agent resolution logs.</p>
        </div>
        {data && (
          <div className="metric-card" style={{ padding: "8px 14px", flexDirection: "row", alignItems: "center", gap: 10 }}>
            <span className="metric-label">SLA Compliance</span>
            <span className="metric-value" style={{ fontSize: 16 }}>
              {data.sla_compliance_rate != null ? `${data.sla_compliance_rate}%` : "N/A"}
            </span>
          </div>
        )}
      </div>

      {loading ? (
        <LoadingState message="Computing analytics..." />
      ) : error ? (
        <div className="card">
          <ErrorState message={error} onRetry={loadAnalytics} />
        </div>
      ) : (
        <>
          <section className="card" style={{ marginBottom: 16 }}>
            <div className="card-header">
              <h2 className="card-title">14-Day Ticket Volume</h2>
              <div style={{ display: "flex", gap: 14, fontSize: 12, color: "var(--text-muted)" }}>
                <span style={{ display: "inline-flex", alignItems: "center", gap: 5 }}>
                  <span style={{ width: 8, height: 8, background: "var(--accent-primary)", borderRadius: 2 }} />
                  Created
                </span>
                <span style={{ display: "inline-flex", alignItems: "center", gap: 5 }}>
                  <span style={{ width: 8, height: 8, background: "#10b981", borderRadius: 2 }} />
                  Resolved
                </span>
              </div>
            </div>
            <div className="card-body">
              <div className="volume-chart">
                {data.volume_last_14_days.map((day) => (
                  <div
                    key={day.date}
                    className="volume-col"
                    title={`${day.date}: ${day.created} created, ${day.resolved} resolved`}
                  >
                    <div className="volume-bars">
                      <div
                        className="volume-bar-created"
                        style={{ height: `${Math.max((day.created / maxVolume) * 90, day.created ? 6 : 2)}px` }}
                      />
                      <div
                        className="volume-bar-resolved"
                        style={{ height: `${Math.max((day.resolved / maxVolume) * 90, day.resolved ? 6 : 2)}px` }}
                      />
                    </div>
                    <span className="volume-date">{day.date.slice(5)}</span>
                  </div>
                ))}
              </div>
            </div>
          </section>

          <div className="two-col-grid">
            <BreakdownCard title="Tickets by Status" rows={data.by_status} labelKey="status" />
            <BreakdownCard title="Tickets by Priority" rows={data.by_priority} labelKey="priority" />
          </div>

          <div className="two-col-grid">
            <BreakdownCard
              title="Tickets by Category"
              rows={data.by_category}
              labelKey="category_name"
            />
            <section className="card">
              <div className="card-header">
                <h2 className="card-title">Agent Performance</h2>
              </div>
              <div className="table-scroll">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Agent</th>
                      <th>Open</th>
                      <th>Resolved</th>
                      <th>Avg Resolution</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.agent_performance.map((agent) => (
                      <tr key={agent.agent_id}>
                        <td>
                          <div style={{ fontWeight: 500 }}>{agent.agent_name}</div>
                          <div style={{ fontSize: 11.5, color: "var(--text-muted)" }}>
                            {agent.department || "Support"}
                          </div>
                        </td>
                        <td className="mono">{agent.open_tickets}</td>
                        <td className="mono">{agent.resolved_tickets}</td>
                        <td className="mono">
                          {agent.avg_resolution_hours != null
                            ? `${agent.avg_resolution_hours}h`
                            : "—"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          </div>
        </>
      )}
    </AppShell>
  );
}
