import React, { useCallback, useEffect, useState } from "react";
import { UserPlus } from "lucide-react";
import { AppShell } from "../../components/layout/AppShell.jsx";
import { RoleBadge } from "../../components/ui/Badges.jsx";
import { Modal } from "../../components/ui/Modal.jsx";
import { ErrorState, LoadingState } from "../../components/feedback/States.jsx";
import { useToast } from "../../components/feedback/Toast.jsx";
import { adminApi } from "../../services/endpoints.js";
import { formatDateTime } from "../../utils/format.js";

export function AdminAgentsPage() {
  const { addToast } = useToast();
  const [agents, setAgents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState("");
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    department: "Customer Support",
    phone: "",
    password: "",
  });

  const loadAgents = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const list = await adminApi.agents();
      setAgents(list);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAgents();
  }, [loadAgents]);

  const handleCreateAgent = async (e) => {
    e.preventDefault();
    setFormError("");
    setSaving(true);
    try {
      await adminApi.createAgent({
        ...form,
        full_name: form.full_name.trim(),
        email: form.email.trim(),
        department: form.department.trim() || "Customer Support",
        phone: form.phone.trim() || null,
      });
      addToast("Support agent account created.", "success");
      setModalOpen(false);
      setForm({ full_name: "", email: "", department: "Customer Support", phone: "", password: "" });
      await loadAgents();
    } catch (err) {
      setFormError(err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <AppShell title="Support Agents">
      <div className="page-header">
        <div>
          <h1>Support Agents</h1>
          <p>Provision support staff accounts and monitor current ticket workloads.</p>
        </div>
        <button type="button" className="btn btn-primary" onClick={() => setModalOpen(true)}>
          <UserPlus size={15} /> Add Support Agent
        </button>
      </div>

      <section className="card">
        {loading ? (
          <LoadingState message="Loading support agents..." />
        ) : error ? (
          <ErrorState message={error} onRetry={loadAgents} />
        ) : (
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Department</th>
                  <th>Role</th>
                  <th>Status</th>
                  <th>Open</th>
                  <th>Resolved</th>
                  <th>Total Assigned</th>
                  <th>Last Login</th>
                </tr>
              </thead>
              <tbody>
                {agents.map((agent) => (
                  <tr key={agent.id}>
                    <td style={{ fontWeight: 500 }}>{agent.full_name}</td>
                    <td style={{ color: "var(--text-secondary)" }}>{agent.email}</td>
                    <td>{agent.department || "—"}</td>
                    <td><RoleBadge role={agent.role} /></td>
                    <td>
                      <span className={`badge ${agent.is_active ? "badge-green" : "badge-neutral"}`}>
                        {agent.is_active ? "Active" : "Inactive"}
                      </span>
                    </td>
                    <td className="mono">{agent.open_count}</td>
                    <td className="mono">{agent.resolved_count}</td>
                    <td className="mono">{agent.assigned_count}</td>
                    <td style={{ color: "var(--text-muted)", whiteSpace: "nowrap" }}>
                      {formatDateTime(agent.last_login_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <Modal
        open={modalOpen}
        title="Add Support Agent"
        onClose={() => setModalOpen(false)}
        footer={
          <>
            <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>
              Cancel
            </button>
            <button type="submit" form="create-agent-form" className="btn btn-primary" disabled={saving}>
              {saving ? "Creating..." : "Create Agent"}
            </button>
          </>
        }
      >
        <form id="create-agent-form" className="form-stack" onSubmit={handleCreateAgent}>
          {formError && <div className="alert alert-error">{formError}</div>}
          <div className="field">
            <label htmlFor="agent-name">Full name</label>
            <input
              id="agent-name"
              className="input"
              value={form.full_name}
              onChange={(e) => setForm((p) => ({ ...p, full_name: e.target.value }))}
              required
            />
          </div>
          <div className="field">
            <label htmlFor="agent-email">Work email</label>
            <input
              id="agent-email"
              type="email"
              className="input"
              value={form.email}
              onChange={(e) => setForm((p) => ({ ...p, email: e.target.value }))}
              required
            />
          </div>
          <div className="form-grid-2">
            <div className="field">
              <label htmlFor="agent-dept">Department</label>
              <input
                id="agent-dept"
                className="input"
                value={form.department}
                onChange={(e) => setForm((p) => ({ ...p, department: e.target.value }))}
              />
            </div>
            <div className="field">
              <label htmlFor="agent-phone">Phone (optional)</label>
              <input
                id="agent-phone"
                className="input"
                value={form.phone}
                onChange={(e) => setForm((p) => ({ ...p, phone: e.target.value }))}
              />
            </div>
          </div>
          <div className="field">
            <label htmlFor="agent-password">Temporary password</label>
            <input
              id="agent-password"
              type="password"
              className="input"
              placeholder="Min. 8 chars with letter and number"
              value={form.password}
              onChange={(e) => setForm((p) => ({ ...p, password: e.target.value }))}
              required
            />
          </div>
        </form>
      </Modal>
    </AppShell>
  );
}
