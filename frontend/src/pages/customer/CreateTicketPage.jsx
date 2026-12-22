import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft, Paperclip } from "lucide-react";
import { AppShell } from "../../components/layout/AppShell.jsx";
import { useToast } from "../../components/feedback/Toast.jsx";
import { categoryApi, ticketApi } from "../../services/endpoints.js";

export function CreateTicketPage() {
  const navigate = useNavigate();
  const { addToast } = useToast();

  const [categories, setCategories] = useState([]);
  const [form, setForm] = useState({
    subject: "",
    description: "",
    category_id: "",
    priority: "MEDIUM",
  });
  const [attachment, setAttachment] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    categoryApi
      .list()
      .then((list) => {
        setCategories(list);
        if (list.length > 0) {
          setForm((prev) => ({ ...prev, category_id: String(list[0].id) }));
        }
      })
      .catch((err) => setError(err.message));
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");

    if (form.subject.trim().length < 4) {
      setError("Subject must be at least 4 characters.");
      return;
    }
    if (form.description.trim().length < 10) {
      setError("Please provide at least 10 characters describing the issue.");
      return;
    }
    if (!form.category_id) {
      setError("Please select a category.");
      return;
    }

    setSubmitting(true);
    try {
      const created = await ticketApi.create({
        subject: form.subject.trim(),
        description: form.description.trim(),
        category_id: Number(form.category_id),
        priority: form.priority,
      });

      if (attachment) {
        try {
          await ticketApi.uploadAttachment(created.id, attachment);
        } catch (uploadErr) {
          addToast(
            `Ticket created, but attachment failed: ${uploadErr.message}`,
            "error"
          );
          navigate(`/tickets/${created.id}`);
          return;
        }
      }

      addToast(`Ticket ${created.ticket_number} submitted.`, "success");
      navigate(`/tickets/${created.id}`);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AppShell title="Create Ticket">
      <div style={{ marginBottom: 14 }}>
        <button
          type="button"
          className="btn btn-ghost btn-sm"
          onClick={() => navigate("/customer/tickets")}
        >
          <ArrowLeft size={14} /> Back to My Tickets
        </button>
      </div>

      <div className="page-header">
        <div>
          <h1>Submit a Support Ticket</h1>
          <p>Share clear details so our support engineers can resolve your request quickly.</p>
        </div>
      </div>

      <section className="card" style={{ maxWidth: 760 }}>
        <div className="card-body">
          <form className="form-stack" onSubmit={handleSubmit} noValidate>
            {error && <div className="alert alert-error">{error}</div>}

            <div className="field">
              <label htmlFor="ticket-subject">Subject</label>
              <input
                id="ticket-subject"
                className="input"
                placeholder="Brief summary of the issue"
                value={form.subject}
                onChange={(e) => setForm((p) => ({ ...p, subject: e.target.value }))}
                maxLength={200}
                required
              />
            </div>

            <div className="form-grid-2">
              <div className="field">
                <label htmlFor="ticket-category">Category</label>
                <select
                  id="ticket-category"
                  className="select"
                  value={form.category_id}
                  onChange={(e) => setForm((p) => ({ ...p, category_id: e.target.value }))}
                  required
                >
                  {categories.map((cat) => (
                    <option key={cat.id} value={cat.id}>
                      {cat.name} (SLA {cat.default_sla_hours}h)
                    </option>
                  ))}
                </select>
              </div>

              <div className="field">
                <label htmlFor="ticket-priority">Priority</label>
                <select
                  id="ticket-priority"
                  className="select"
                  value={form.priority}
                  onChange={(e) => setForm((p) => ({ ...p, priority: e.target.value }))}
                >
                  <option value="LOW">Low — General question</option>
                  <option value="MEDIUM">Medium — Standard issue</option>
                  <option value="HIGH">High — Business impact</option>
                  <option value="URGENT">Urgent — Critical outage</option>
                </select>
              </div>
            </div>

            <div className="field">
              <label htmlFor="ticket-description">Detailed description</label>
              <textarea
                id="ticket-description"
                className="textarea"
                style={{ minHeight: 160 }}
                placeholder="Include steps to reproduce, affected workspace/users, and any error messages..."
                value={form.description}
                onChange={(e) => setForm((p) => ({ ...p, description: e.target.value }))}
                required
              />
            </div>

            <div className="field">
              <label htmlFor="ticket-file">Attachment (optional)</label>
              <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
                <input
                  id="ticket-file"
                  type="file"
                  accept=".pdf,.png,.jpg,.jpeg,.txt,.csv,.log,.docx,.xlsx"
                  onChange={(e) => setAttachment(e.target.files?.[0] || null)}
                />
                {attachment && (
                  <span className="badge badge-neutral">
                    <Paperclip size={11} /> {attachment.name}
                  </span>
                )}
              </div>
              <span className="field-hint">
                Allowed: PDF, PNG, JPG, TXT, CSV, LOG, DOCX, XLSX (max 10 MB).
              </span>
            </div>

            <div style={{ display: "flex", justifyContent: "flex-end", gap: 8, paddingTop: 6 }}>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => navigate("/customer/tickets")}
                disabled={submitting}
              >
                Cancel
              </button>
              <button type="submit" className="btn btn-primary" disabled={submitting}>
                {submitting ? "Submitting..." : "Submit Ticket"}
              </button>
            </div>
          </form>
        </div>
      </section>
    </AppShell>
  );
}
