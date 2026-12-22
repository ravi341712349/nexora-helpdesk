import React, { useCallback, useEffect, useState } from "react";
import { Search } from "lucide-react";
import { AppShell } from "../../components/layout/AppShell.jsx";
import { RoleBadge } from "../../components/ui/Badges.jsx";
import { Pagination } from "../../components/ui/Pagination.jsx";
import { ConfirmDialog } from "../../components/ui/ConfirmDialog.jsx";
import { ErrorState, LoadingState } from "../../components/feedback/States.jsx";
import { useToast } from "../../components/feedback/Toast.jsx";
import { adminApi } from "../../services/endpoints.js";
import { useAuth } from "../../context/AuthContext.jsx";
import { formatShortDate } from "../../utils/format.js";

export function AdminUsersPage() {
  const { user: currentUser } = useAuth();
  const { addToast } = useToast();

  const [data, setData] = useState({ items: [], meta: null });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [filters, setFilters] = useState({ search: "", role: "", page: 1, page_size: 15 });
  const [confirmTarget, setConfirmTarget] = useState(null);
  const [mutating, setMutating] = useState(false);

  const loadUsers = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await adminApi.users(filters);
      setData(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => {
    const timer = setTimeout(loadUsers, filters.search ? 250 : 0);
    return () => clearTimeout(timer);
  }, [loadUsers, filters.search]);

  const handleToggleActive = async () => {
    if (!confirmTarget) return;
    setMutating(true);
    try {
      await adminApi.updateUser(confirmTarget.id, { is_active: !confirmTarget.is_active });
      addToast(
        `${confirmTarget.full_name} ${confirmTarget.is_active ? "deactivated" : "reactivated"}.`,
        "success"
      );
      setConfirmTarget(null);
      await loadUsers();
    } catch (err) {
      addToast(err.message, "error");
    } finally {
      setMutating(false);
    }
  };

  return (
    <AppShell title="User Management">
      <div className="page-header">
        <div>
          <h1>Users</h1>
          <p>Review customer and staff accounts and control workspace access.</p>
        </div>
      </div>

      <section className="card">
        <div className="table-toolbar">
          <div className="search-input-wrap">
            <Search size={14} />
            <input
              className="input input-sm"
              placeholder="Search name, email, or department..."
              value={filters.search}
              onChange={(e) => setFilters((p) => ({ ...p, search: e.target.value, page: 1 }))}
            />
          </div>
          <select
            className="select select-sm"
            style={{ width: 150 }}
            value={filters.role}
            onChange={(e) => setFilters((p) => ({ ...p, role: e.target.value, page: 1 }))}
          >
            <option value="">All roles</option>
            <option value="ADMIN">Admin</option>
            <option value="AGENT">Agent</option>
            <option value="CUSTOMER">Customer</option>
          </select>
        </div>

        {loading ? (
          <LoadingState message="Loading users..." />
        ) : error ? (
          <ErrorState message={error} onRetry={loadUsers} />
        ) : (
          <>
            <div className="table-scroll">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Email</th>
                    <th>Department</th>
                    <th>Role</th>
                    <th>Status</th>
                    <th>Created</th>
                    <th style={{ textAlign: "right" }}>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((u) => (
                    <tr key={u.id}>
                      <td style={{ fontWeight: 500 }}>{u.full_name}</td>
                      <td style={{ color: "var(--text-secondary)" }}>{u.email}</td>
                      <td>{u.department || "—"}</td>
                      <td><RoleBadge role={u.role} /></td>
                      <td>
                        <span className={`badge ${u.is_active ? "badge-green" : "badge-neutral"}`}>
                          {u.is_active ? "Active" : "Inactive"}
                        </span>
                      </td>
                      <td style={{ color: "var(--text-muted)" }}>{formatShortDate(u.created_at)}</td>
                      <td style={{ textAlign: "right" }}>
                        {u.id !== currentUser?.id ? (
                          <button
                            type="button"
                            className="btn btn-secondary btn-sm"
                            onClick={() => setConfirmTarget(u)}
                          >
                            {u.is_active ? "Deactivate" : "Reactivate"}
                          </button>
                        ) : (
                          <span style={{ fontSize: 12, color: "var(--text-muted)" }}>You</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination
              meta={data.meta}
              onPageChange={(page) => setFilters((p) => ({ ...p, page }))}
            />
          </>
        )}
      </section>

      <ConfirmDialog
        open={Boolean(confirmTarget)}
        title={confirmTarget?.is_active ? "Deactivate account" : "Reactivate account"}
        message={
          confirmTarget?.is_active
            ? `Deactivating ${confirmTarget.full_name} (${confirmTarget.email}) will immediately revoke their access to Nexora.`
            : `Reactivate ${confirmTarget?.full_name} (${confirmTarget?.email})?`
        }
        confirmLabel={confirmTarget?.is_active ? "Deactivate" : "Reactivate"}
        confirmVariant={confirmTarget?.is_active ? "btn-danger" : "btn-primary"}
        loading={mutating}
        onConfirm={handleToggleActive}
        onCancel={() => setConfirmTarget(null)}
      />
    </AppShell>
  );
}
