import React from "react";
import { formatLabel } from "../../utils/format.js";

const STATUS_CLASS = {
  NEW: "badge-indigo",
  OPEN: "badge-blue",
  IN_PROGRESS: "badge-blue",
  WAITING_FOR_CUSTOMER: "badge-amber",
  RESOLVED: "badge-green",
  CLOSED: "badge-neutral",
};

const PRIORITY_CLASS = {
  LOW: "badge-neutral",
  MEDIUM: "badge-blue",
  HIGH: "badge-amber",
  URGENT: "badge-red",
};

const ROLE_CLASS = {
  ADMIN: "badge-indigo",
  AGENT: "badge-blue",
  CUSTOMER: "badge-neutral",
};

export function StatusBadge({ status }) {
  return (
    <span className={`badge ${STATUS_CLASS[status] || "badge-neutral"}`}>
      <span className="badge-dot" />
      {formatLabel(status)}
    </span>
  );
}

export function PriorityBadge({ priority }) {
  return (
    <span className={`badge ${PRIORITY_CLASS[priority] || "badge-neutral"}`}>
      {formatLabel(priority)}
    </span>
  );
}

export function RoleBadge({ role }) {
  return (
    <span className={`badge ${ROLE_CLASS[role] || "badge-neutral"}`}>
      {formatLabel(role)}
    </span>
  );
}
