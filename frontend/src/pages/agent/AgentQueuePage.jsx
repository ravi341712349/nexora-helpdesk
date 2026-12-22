import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Search } from "lucide-react";
import { AppShell } from "../../components/layout/AppShell.jsx";
import { TicketTable } from "../../components/ui/TicketTable.jsx";
import { ticketApi } from "../../services/endpoints.js";

export function AgentQueuePage() {
  const navigate = useNavigate();

  const [data, setData] = useState({ items: [], meta: null });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [filters, setFilters] = useState({
    scope: "assigned",
    search: "",
    status: "",
    priority: "",
    sort_by: "priority",
    sort_order: "desc",
    page: 1,
    page_size: 15,
  });

  const loadTickets = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await ticketApi.list(filters);
      setData(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => {
    const timer = setTimeout(loadTickets, filters.search ? 250 : 0);
    return () => clearTimeout(timer);
  }, [loadTickets, filters.search]);

  const updateFilter = (key, value) =>
    setFilters((prev) => ({ ...prev, [key]: value, page: 1 }));

  return (
    <AppShell title="Ticket Queue">
      <div className="page-header">
        <div>
          <h1>Ticket Queue</h1>
          <p>Work through assigned requests or accept tickets waiting in the unassigned pool.</p>
        </div>
        <div className="tabs">
          {[
            ["assigned", "Assigned to Me"],
            ["unassigned", "Unassigned"],
            ["all", "All Accessible"],
          ].map(([key, label]) => (
            <button
              key={key}
              type="button"
              className={`tab-btn ${filters.scope === key ? "active" : ""}`}
              onClick={() => updateFilter("scope", key)}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      <section className="card">
        <div className="table-toolbar">
          <div className="search-input-wrap">
            <Search size={14} />
            <input
              className="input input-sm"
              placeholder="Search ticket number or subject..."
              value={filters.search}
              onChange={(e) => updateFilter("search", e.target.value)}
            />
          </div>
          <select
            className="select select-sm"
            style={{ width: 170 }}
            value={filters.status}
            onChange={(e) => updateFilter("status", e.target.value)}
          >
            <option value="">All statuses</option>
            <option value="NEW">New</option>
            <option value="OPEN">Open</option>
            <option value="IN_PROGRESS">In Progress</option>
            <option value="WAITING_FOR_CUSTOMER">Waiting for Customer</option>
            <option value="RESOLVED">Resolved</option>
            <option value="CLOSED">Closed</option>
          </select>
          <select
            className="select select-sm"
            style={{ width: 140 }}
            value={filters.priority}
            onChange={(e) => updateFilter("priority", e.target.value)}
          >
            <option value="">All priorities</option>
            <option value="LOW">Low</option>
            <option value="MEDIUM">Medium</option>
            <option value="HIGH">High</option>
            <option value="URGENT">Urgent</option>
          </select>
        </div>

        <TicketTable
          items={data.items}
          meta={data.meta}
          loading={loading}
          error={error}
          showCustomer
          onRetry={loadTickets}
          onRowClick={(t) => navigate(`/tickets/${t.id}`)}
          onPageChange={(page) => setFilters((prev) => ({ ...prev, page }))}
        />
      </section>
    </AppShell>
  );
}
