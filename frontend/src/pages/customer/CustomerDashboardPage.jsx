import React, { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { PlusCircle } from "lucide-react";
import { AppShell } from "../../components/layout/AppShell.jsx";
import { TicketTable } from "../../components/ui/TicketTable.jsx";
import { ErrorState, LoadingState } from "../../components/feedback/States.jsx";
import { dashboardApi, ticketApi } from "../../services/endpoints.js";
import { useAuth } from "../../context/AuthContext.jsx";

export function CustomerDashboardPage() {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [metrics, setMetrics] = useState(null);
  const [recent, setRecent] = useState({ items: [], meta: null });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadData = useCallback(async () => {
    setError("");
    setLoading(true);
    try {
      const [stats, tickets] = await Promise.all([
        dashboardApi.customer(),
        ticketApi.list({ page: 1, page_size: 6, sort_by: "updated_at", sort_order: "desc" }),
      ]);
      setMetrics(stats);
      setRecent(tickets);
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
    <AppShell title="Customer Dashboard">
      <div className="page-header">
        <div>
          <h1>Welcome back, {user?.full_name?.split(" ")[0]}</h1>
          <p>Track your active requests and submit new support tickets.</p>
        </div>
        <div className="page-actions">
          <Link to="/customer/tickets/new" className="btn btn-primary">
            <PlusCircle size={15} /> Create Ticket
          </Link>
        </div>
      </div>

      {loading ? (
        <LoadingState message="Loading your dashboard..." />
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
              <span className="metric-label">Active / Open</span>
              <span className="metric-value">{metrics.open_tickets}</span>
            </div>
            <div className="metric-card">
              <span className="metric-label">Waiting on You</span>
              <span className="metric-value">{metrics.waiting_on_me}</span>
            </div>
            <div className="metric-card">
              <span className="metric-label">Resolved</span>
              <span className="metric-value">{metrics.resolved_tickets}</span>
            </div>
            <div className="metric-card">
              <span className="metric-label">Closed</span>
              <span className="metric-value">{metrics.closed_tickets}</span>
            </div>
          </div>

          <section className="card">
            <div className="card-header">
              <h2 className="card-title">Recent Requests</h2>
              <Link to="/customer/tickets" className="btn btn-ghost btn-sm">
                View all
              </Link>
            </div>
            <TicketTable
              items={recent.items}
              meta={null}
              loading={false}
              error=""
              onRowClick={(t) => navigate(`/tickets/${t.id}`)}
              onPageChange={() => {}}
              emptyTitle="No support tickets yet"
              emptyDescription="Need help from our team? Submit your first ticket and track progress here."
              emptyAction={
                <Link to="/customer/tickets/new" className="btn btn-primary btn-sm">
                  Create Ticket
                </Link>
              }
            />
          </section>
        </>
      )}
    </AppShell>
  );
}
