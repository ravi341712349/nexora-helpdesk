import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Search } from "lucide-react";
import { AppShell } from "../../components/layout/AppShell.jsx";
import { TicketTable } from "../../components/ui/TicketTable.jsx";
import { adminApi, categoryApi, ticketApi } from "../../services/endpoints.js";

export function AdminTicketsPage() {
  const navigate = useNavigate();

  const [data, setData] = useState({ items: [], meta: null });
  const [categories, setCategories] = useState([]);
  const [agents, setAgents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [filters, setFilters] = useState({
    search: "",
    status: "",
    priority: "",
    category_id: "",
    assigned_agent_id: "",
    overdue: false,
    sort_by: "created_at",
    sort_order: "desc",
    page: 1,
    page_size: 15,
  });

  useEffect(() => {
    Promise.all([categoryApi.list(true), adminApi.agents()])
      .then(([cats, agentList]) => {
        setCategories(cats);
        setAgents(agentList);
      })
      .catch(() => {});
  }, []);

  const loadTickets = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await ticketApi.list({
        ...filters,
        overdue: filters.overdue ? "true" : "",
      });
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
    <AppShell title="All Tickets">
      <div className="page-header">
        <div>
          <h1>All Tickets</h1>
          <p>Server-side search, filtering, sorting, and pagination across the entire organization.</p>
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
            style={{ width: 160 }}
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
            style={{ width: 130 }}
            value={filters.priority}
            onChange={(e) => updateFilter("priority", e.target.value)}
          >
            <option value="">All priorities</option>
            <option value="LOW">Low</option>
            <option value="MEDIUM">Medium</option>
            <option value="HIGH">High</option>
            <option value="URGENT">Urgent</option>
          </select>

          <select
            className="select select-sm"
            style={{ width: 155 }}
            value={filters.category_id}
            onChange={(e) => updateFilter("category_id", e.target.value)}
          >
            <option value="">All categories</option>
            {categories.map((cat) => (
              <option key={cat.id} value={cat.id}>
                {cat.name}
              </option>
            ))}
          </select>

          <select
            className="select select-sm"
            style={{ width: 155 }}
            value={filters.assigned_agent_id}
            onChange={(e) => updateFilter("assigned_agent_id", e.target.value)}
          >
            <option value="">All agents</option>
            {agents.map((a) => (
              <option key={a.id} value={a.id}>
                {a.full_name}
              </option>
            ))}
          </select>

          <select
            className="select select-sm"
            style={{ width: 145 }}
            value={filters.sort_by}
            onChange={(e) => updateFilter("sort_by", e.target.value)}
          >
            <option value="created_at">Sort: Created</option>
            <option value="updated_at">Sort: Updated</option>
            <option value="priority">Sort: Priority</option>
            <option value="due_at">Sort: SLA Target</option>
            <option value="status">Sort: Status</option>
          </select>

          <label style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: 12.5, color: "var(--text-secondary)", cursor: "pointer" }}>
            <input
              type="checkbox"
              checked={filters.overdue}
              onChange={(e) => updateFilter("overdue", e.target.checked)}
            />
            Overdue only
          </label>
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
