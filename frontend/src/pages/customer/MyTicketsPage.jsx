import React, { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { PlusCircle, Search } from "lucide-react";
import { AppShell } from "../../components/layout/AppShell.jsx";
import { TicketTable } from "../../components/ui/TicketTable.jsx";
import { ticketApi } from "../../services/endpoints.js";

export function MyTicketsPage() {
  const navigate = useNavigate();

  const [data, setData] = useState({ items: [], meta: null });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [filters, setFilters] = useState({
    search: "",
    status: "",
    priority: "",
    sort_by: "created_at",
    sort_order: "desc",
    page: 1,
    page_size: 12,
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
    <AppShell title="My Tickets">
      <div className="page-header">
        <div>
          <h1>My Tickets</h1>
          <p>View, search, and track every support request you have submitted.</p>
        </div>
        <Link to="/customer/tickets/new" className="btn btn-primary">
          <PlusCircle size={15} /> Create Ticket
        </Link>
      </div>

      <section className="card">
        <div className="table-toolbar">
          <div className="search-input-wrap">
            <Search size={14} />
            <input
              type="text"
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
          onRetry={loadTickets}
          onRowClick={(t) => navigate(`/tickets/${t.id}`)}
          onPageChange={(page) => setFilters((prev) => ({ ...prev, page }))}
          emptyAction={
            <Link to="/customer/tickets/new" className="btn btn-primary btn-sm">
              Create Ticket
            </Link>
          }
        />
      </section>
    </AppShell>
  );
}
