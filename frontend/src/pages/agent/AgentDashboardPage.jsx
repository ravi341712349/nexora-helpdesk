import React, { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AppShell } from "../../components/layout/AppShell.jsx";
import { TicketTable } from "../../components/ui/TicketTable.jsx";
import { ErrorState, LoadingState } from "../../components/feedback/States.jsx";
import { dashboardApi, ticketApi } from "../../services/endpoints.js";
import { useAuth } from "../../context/AuthContext.jsx";

export function AgentDashboardPage() {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [metrics, setMetrics] = useState(null);
  const [assigned, setAssigned] = useState({ items: [] });
  const [unassigned, setUnassigned] = useState({ items: [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [stats, myTickets, queue] = await Promise.all([
        dashboardApi.agent(),
        ticketApi.list({ scope: "assigned", page: 1, page_size: 5, sort_by: "priority", sort_order: "desc" }),
        ticketApi.list({ scope: "unassigned", page: 1, page_size: 5 }),
      ]);
      setMetrics(stats);
      setAssigned(myTickets);
      setUnassigned(queue);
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
    <AppShell title="Agent Dashboard">
      <div className="page-header">
        <div>
          <h1>Agent Workspace — {user?.full_name}</h1>
          <p>Prioritize your assigned requests and pick up unassigned tickets from the queue.</p>
        </div>
        <Link to="/agent/tickets" className="btn btn-primary">
          Open Ticket Queue
        </Link>
      </div>

      {loading ? (
        <LoadingState message="Loading queue metrics..." />
      ) : error ? (
        <div className="card">
          <ErrorState message={error} onRetry={loadData} />
        </div>
      ) : (
        <>
          <div className="metrics-grid">
            <div className="metric-card">
              <span className="metric-label">Assigned to Me</span>
              <span className="metric-value">{metrics.assigned_total}</span>
            </div>
            <div className="metric-card">
              <span className="metric-label">In Progress</span>
              <span className="metric-value">{metrics.in_progress_assigned}</span>
            </div>
            <div className="metric-card">
              <span className="metric-label">Waiting Customer</span>
              <span className="metric-value">{metrics.waiting_customer}</span>
            </div>
            <div className="metric-card">
              <span className="metric-label">Overdue</span>
              <span className={`metric-value ${metrics.overdue_assigned > 0 ? "danger" : ""}`}>
                {metrics.overdue_assigned}
              </span>
            </div>
            <div className="metric-card">
              <span className="metric-label">Unassigned Queue</span>
              <span className="metric-value">{metrics.unassigned_queue}</span>
            </div>
            <div className="metric-card">
              <span className="metric-label">Resolved by Me</span>
              <span className="metric-value">{metrics.resolved_by_me}</span>
            </div>
          </div>

          <section className="card" style={{ marginBottom: 16 }}>
            <div className="card-header">
              <h2 className="card-title">My Assigned Tickets</h2>
              <Link to="/agent/tickets" className="btn btn-ghost btn-sm">
                View all
              </Link>
            </div>
            <TicketTable
              items={assigned.items}
              meta={null}
              loading={false}
              error=""
              showCustomer
              showAssignee={false}
              onRowClick={(t) => navigate(`/tickets/${t.id}`)}
              onPageChange={() => {}}
              emptyTitle="No assigned tickets"
              emptyDescription="Pick up an unassigned ticket from the queue below."
            />
          </section>

          <section className="card">
            <div className="card-header">
              <h2 className="card-title">Unassigned Queue</h2>
            </div>
            <TicketTable
              items={unassigned.items}
              meta={null}
              loading={false}
              error=""
              showCustomer
              showAssignee={false}
              onRowClick={(t) => navigate(`/tickets/${t.id}`)}
              onPageChange={() => {}}
              emptyTitle="Queue is clear"
              emptyDescription="There are no unassigned tickets waiting right now."
            />
          </section>
        </>
      )}
    </AppShell>
  );
}
