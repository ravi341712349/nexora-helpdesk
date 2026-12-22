import React, { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AppShell } from "../../components/layout/AppShell.jsx";
import { TicketTable } from "../../components/ui/TicketTable.jsx";
import { ErrorState, LoadingState } from "../../components/feedback/States.jsx";
import { adminApi, ticketApi } from "../../services/endpoints.js";
import { formatDateTime } from "../../utils/format.js";

export function AdminDashboardPage() {
  const navigate = useNavigate();
  const [metrics, setMetrics] = useState(null);
  const [tickets, setTickets] = useState({ items: [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [dash, recentTickets] = await Promise.all([
        adminApi.dashboard(),
        ticketApi.list({ page: 1, page_size: 6, sort_by: "updated_at", sort_order: "desc" }),
      ]);
      setMetrics(dash);
      setTickets(recentTickets);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  return (
    <AppShell title="Admin Dashboard">
      <div className="page-header">
        <div>
          <h1>Operations Overview</h1>
          <p>Live helpdesk status, SLA alerts, and team resolution performance.</p>
        </div>
        <div className="page-actions">
          <Link to="/admin/analytics" className="btn btn-secondary">
            View Analytics
          </Link>
          <Link to="/admin/tickets" className="btn btn-primary">
            Manage Tickets
          </Link>
        </div>
      </div>

      {loading ? (
        <LoadingState message="Loading live metrics..." />
      ) : error ? (
        <div className="card">
          <ErrorState message={error} onRetry={loadData} />
        </div>
      ) : (
        <>
          <div className="metrics-grid">
            <div className="metric-card">
              <span className="metric-label">Total Tickets</span>
              <span className="metric-value">{metrics.total_tickets}</span>
            </div>
            <div className="metric-card">
              <span className="metric-label">Open / Active</span>
              <span className="metric-value">{metrics.open_tickets}</span>
              <span className="metric-sub">{metrics.unassigned_tickets} unassigned</span>
            </div>
            <div className="metric-card">
              <span className="metric-label">Pending Customer</span>
              <span className="metric-value">{metrics.pending_tickets}</span>
            </div>
            <div className="metric-card">
              <span className="metric-label">Resolved</span>
              <span className="metric-value">{metrics.resolved_tickets}</span>
              <span className="metric-sub">{metrics.closed_tickets} closed</span>
            </div>
            <div className="metric-card">
              <span className="metric-label">Overdue SLA</span>
              <span className={`metric-value ${metrics.overdue_tickets > 0 ? "danger" : ""}`}>
                {metrics.overdue_tickets}
              </span>
            </div>
            <div className="metric-card">
              <span className="metric-label">Avg Resolution</span>
              <span className="metric-value">
                {metrics.avg_resolution_hours != null ? `${metrics.avg_resolution_hours}h` : "—"}
              </span>
              <span className="metric-sub">
                {metrics.total_agents} agents · {metrics.total_customers} customers
              </span>
            </div>
          </div>

          <section className="card" style={{ marginBottom: 16 }}>
            <div className="card-header">
              <h2 className="card-title">Recently Updated Tickets</h2>
              <Link to="/admin/tickets" className="btn btn-ghost btn-sm">
                View all
              </Link>
            </div>
            <TicketTable
              items={tickets.items}
              meta={null}
              loading={false}
              error=""
              showCustomer
              onRowClick={(t) => navigate(`/tickets/${t.id}`)}
              onPageChange={() => {}}
            />
          </section>

          <section className="card">
            <div className="card-header">
              <h2 className="card-title">Recent Activity</h2>
            </div>
            <div className="card-body">
              {!metrics.recent_activity || metrics.recent_activity.length === 0 ? (
                <p style={{ margin: 0, fontSize: 13, color: "var(--text-muted)" }}>
                  No recent activity yet.
                </p>
              ) : (
                <div className="activity-list">
                  {metrics.recent_activity.map((item) => (
                    <div key={item.id} className="activity-item">
                      <span className="activity-dot" />
                      <div>
                        <div style={{ color: "var(--text-primary)" }}>{item.description}</div>
                        <div className="activity-time">{formatDateTime(item.created_at)}</div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </section>
        </>
      )}
    </AppShell>
  );
}
