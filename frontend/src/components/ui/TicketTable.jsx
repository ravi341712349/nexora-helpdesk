import React from "react";
import { AlertTriangle, Ticket as TicketIcon } from "lucide-react";
import { PriorityBadge, StatusBadge } from "./Badges.jsx";
import { Pagination } from "./Pagination.jsx";
import { EmptyState, ErrorState, LoadingState } from "../feedback/States.jsx";
import { formatShortDate } from "../../utils/format.js";

export function TicketTable({
  items,
  meta,
  loading,
  error,
  onRetry,
  onRowClick,
  onPageChange,
  showCustomer = false,
  showAssignee = true,
  emptyTitle = "No tickets found",
  emptyDescription = "Try adjusting your filters or search criteria.",
  emptyAction = null,
}) {
  if (loading) return <LoadingState message="Loading tickets..." />;
  if (error) return <ErrorState message={error} onRetry={onRetry} />;
  if (!items || items.length === 0) {
    return (
      <EmptyState
        icon={TicketIcon}
        title={emptyTitle}
        description={emptyDescription}
        action={emptyAction}
      />
    );
  }

  return (
    <>
      <div className="table-scroll">
        <table className="data-table">
          <thead>
            <tr>
              <th>Ticket</th>
              <th>Subject</th>
              <th>Category</th>
              {showCustomer && <th>Customer</th>}
              {showAssignee && <th>Assignee</th>}
              <th>Priority</th>
              <th>Status</th>
              <th>Created</th>
            </tr>
          </thead>
          <tbody>
            {items.map((ticket) => (
              <tr
                key={ticket.id}
                className="clickable-row"
                onClick={() => onRowClick(ticket)}
              >
                <td className="mono">{ticket.ticket_number}</td>
                <td>
                  <div style={{ display: "flex", alignItems: "center", gap: 7, maxWidth: 340 }}>
                    <span
                      style={{
                        fontWeight: 500,
                        overflow: "hidden",
                        textOverflow: "ellipsis",
                        whiteSpace: "nowrap",
                      }}
                    >
                      {ticket.subject}
                    </span>
                    {ticket.is_overdue && (
                      <span
                        title="Past SLA target"
                        style={{ color: "var(--status-danger-text)", display: "inline-flex" }}
                      >
                        <AlertTriangle size={14} />
                      </span>
                    )}
                  </div>
                </td>
                <td style={{ color: "var(--text-secondary)" }}>
                  {ticket.category?.name || "—"}
                </td>
                {showCustomer && (
                  <td style={{ color: "var(--text-secondary)" }}>
                    {ticket.customer?.full_name || "—"}
                  </td>
                )}
                {showAssignee && (
                  <td style={{ color: ticket.assigned_agent ? "var(--text-primary)" : "var(--text-muted)" }}>
                    {ticket.assigned_agent?.full_name || "Unassigned"}
                  </td>
                )}
                <td>
                  <PriorityBadge priority={ticket.priority} />
                </td>
                <td>
                  <StatusBadge status={ticket.status} />
                </td>
                <td style={{ color: "var(--text-muted)", whiteSpace: "nowrap" }}>
                  {formatShortDate(ticket.created_at)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Pagination meta={meta} onPageChange={onPageChange} />
    </>
  );
}
