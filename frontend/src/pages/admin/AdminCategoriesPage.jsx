import React, { useCallback, useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { AppShell } from "../../components/layout/AppShell.jsx";
import { Modal } from "../../components/ui/Modal.jsx";
import { ErrorState, LoadingState } from "../../components/feedback/States.jsx";
import { useToast } from "../../components/feedback/Toast.jsx";
import { categoryApi } from "../../services/endpoints.js";

export function AdminCategoriesPage() {
  const { addToast } = useToast();
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState({ name: "", description: "", default_sla_hours: 24 });
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);

  const loadCategories = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const list = await categoryApi.list(true);
      setCategories(list);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadCategories();
  }, [loadCategories]);

  const openCreate = () => {
    setEditing(null);
    setForm({ name: "", description: "", default_sla_hours: 24 });
    setFormError("");
    setModalOpen(true);
  };

  const openEdit = (cat) => {
    setEditing(cat);
    setForm({
      name: cat.name,
      description: cat.description || "",
      default_sla_hours: cat.default_sla_hours,
    });
    setFormError("");
    setModalOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setFormError("");
    setSaving(true);
    try {
      const payload = {
        name: form.name.trim(),
        description: form.description.trim() || null,
        default_sla_hours: Number(form.default_sla_hours),
      };
      if (editing) {
        await categoryApi.update(editing.id, payload);
        addToast("Category updated.", "success");
      } else {
        await categoryApi.create(payload);
        addToast("Category created.", "success");
      }
      setModalOpen(false);
      await loadCategories();
    } catch (err) {
      setFormError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const handleToggleActive = async (cat) => {
    try {
      await categoryApi.update(cat.id, { is_active: !cat.is_active });
      addToast(`Category ${cat.is_active ? "disabled" : "enabled"}.`, "success");
      await loadCategories();
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  return (
    <AppShell title="Categories">
      <div className="page-header">
        <div>
          <h1>Ticket Categories & SLA</h1>
          <p>Organize incoming requests and configure default SLA response targets.</p>
        </div>
        <button type="button" className="btn btn-primary" onClick={openCreate}>
          <Plus size={15} /> Add Category
        </button>
      </div>

      <section className="card">
        {loading ? (
          <LoadingState message="Loading categories..." />
        ) : error ? (
          <ErrorState message={error} onRetry={loadCategories} />
        ) : (
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Slug</th>
                  <th>Description</th>
                  <th>Default SLA</th>
                  <th>Status</th>
                  <th style={{ textAlign: "right" }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {categories.map((cat) => (
                  <tr key={cat.id}>
                    <td style={{ fontWeight: 500 }}>{cat.name}</td>
                    <td className="mono">{cat.slug}</td>
                    <td style={{ color: "var(--text-secondary)", maxWidth: 320 }}>
                      {cat.description || "—"}
                    </td>
                    <td className="mono">{cat.default_sla_hours}h</td>
                    <td>
                      <span className={`badge ${cat.is_active ? "badge-green" : "badge-neutral"}`}>
                        {cat.is_active ? "Active" : "Disabled"}
                      </span>
                    </td>
                    <td style={{ textAlign: "right", whiteSpace: "nowrap" }}>
                      <button
                        type="button"
                        className="btn btn-ghost btn-sm"
                        onClick={() => openEdit(cat)}
                      >
                        Edit
                      </button>
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        style={{ marginLeft: 6 }}
                        onClick={() => handleToggleActive(cat)}
                      >
                        {cat.is_active ? "Disable" : "Enable"}
                      </button>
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
        title={editing ? "Edit Category" : "New Category"}
        onClose={() => setModalOpen(false)}
        footer={
          <>
            <button type="button" className="btn btn-secondary" onClick={() => setModalOpen(false)}>
              Cancel
            </button>
            <button type="submit" form="category-form" className="btn btn-primary" disabled={saving}>
              {saving ? "Saving..." : editing ? "Save Changes" : "Create Category"}
            </button>
          </>
        }
      >
        <form id="category-form" className="form-stack" onSubmit={handleSave}>
          {formError && <div className="alert alert-error">{formError}</div>}
          <div className="field">
            <label htmlFor="cat-name">Category name</label>
            <input
              id="cat-name"
              className="input"
              value={form.name}
              onChange={(e) => setForm((p) => ({ ...p, name: e.target.value }))}
              required
            />
          </div>
          <div className="field">
            <label htmlFor="cat-desc">Description</label>
            <input
              id="cat-desc"
              className="input"
              value={form.description}
              onChange={(e) => setForm((p) => ({ ...p, description: e.target.value }))}
            />
          </div>
          <div className="field">
            <label htmlFor="cat-sla">Default SLA target (hours)</label>
            <input
              id="cat-sla"
              type="number"
              min={1}
              max={720}
              className="input"
              value={form.default_sla_hours}
              onChange={(e) => setForm((p) => ({ ...p, default_sla_hours: e.target.value }))}
              required
            />
          </div>
        </form>
      </Modal>
    </AppShell>
  );
}
