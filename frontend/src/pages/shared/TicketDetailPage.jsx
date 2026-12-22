import React, { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  AlertTriangle,
  ArrowLeft,
  Download,
  Lock,
  Paperclip,
  RotateCcw,
  Send,
  Upload,
} from "lucide-react";
import { AppShell } from "../../components/layout/AppShell.jsx";
import { PriorityBadge, RoleBadge, StatusBadge } from "../../components/ui/Badges.jsx";
import { Modal } from "../../components/ui/Modal.jsx";
import { ErrorState, LoadingState } from "../../components/feedback/States.jsx";
import { useToast } from "../../components/feedback/Toast.jsx";
import { useAuth } from "../../context/AuthContext.jsx";
import { adminApi, categoryApi, ticketApi } from "../../services/endpoints.js";
import {
  formatDateTime,
  formatFileSize,
  formatLabel,
  getHomePathForRole,
  getInitials,
} from "../../utils/format.js";

const PRIORITIES = ["LOW", "MEDIUM", "HIGH", "URGENT"];

export function TicketDetailPage() {
  const { ticketId } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const { addToast } = useToast();
  const fileInputRef = useRef(null);

  const [ticket, setTicket] = useState(null);
  const [messages, setMessages] = useState([]);
  const [categories, setCategories] = useState([]);
  const [agents, setAgents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [replyBody, setReplyBody] = useState("");
  const [composerMode, setComposerMode] = useState("public"); // public | internal
  const [sending, setSending] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [mutating, setMutating] = useState(false);

  const [reopenModalOpen, setReopenModalOpen] = useState(false);
  const [reopenReason, setReopenReason] = useState("");

  const isStaff = user?.role === "ADMIN" || user?.role === "AGENT";
  const isAdmin = user?.role === "ADMIN";
  const isAgentAssignedToMe =
    user?.role === "AGENT" && ticket?.assigned_agent_id === user?.id;
  const canModifyWorkflow = isAdmin || isAgentAssignedToMe;

  const loadAll = useCallback(async () => {
    setError("");
    try {
      const [detail, msgs] = await Promise.all([
        ticketApi.get(ticketId),
        ticketApi.messages(ticketId),
      ]);
      setTicket(detail);
      setMessages(msgs);

      if (isStaff) {
        const cats = await categoryApi.list();
        setCategories(cats);
      }
      if (isAdmin) {
        const agentList = await adminApi.agents();
        setAgents(agentList.filter((a) => a.is_active));
      }
    } catch (err) {
      setError(err.message || "Failed to load ticket.");
    } finally {
      setLoading(false);
    }
  }, [ticketId, isStaff, isAdmin]);

  useEffect(() => {
    setLoading(true);
    loadAll();
  }, [loadAll]);

  const handleBack = () => {
    if (user?.role === "ADMIN") navigate("/admin/tickets");
    else if (user?.role === "AGENT") navigate("/agent/tickets");
    else navigate("/customer/tickets");
  };

  const handleAcceptTicket = async () => {
    setMutating(true);
    try {
      await ticketApi.assign(ticket.id, user.id);
      addToast("Ticket assigned to you.", "success");
      await loadAll();
    } catch (err) {
      addToast(err.message, "error");
    } finally {
      setMutating(false);
    }
  };

  const handleAssignChange = async (e) => {
    const val = e.target.value;
    setMutating(true);
    try {
      await ticketApi.assign(ticket.id, val ? Number(val) : null);
      addToast("Assignment updated.", "success");
      await loadAll();
    } catch (err) {
      addToast(err.message, "error");
    } finally {
      setMutating(false);
    }
  };

  const handleStatusChange = async (e) => {
    const nextStatus = e.target.value;
    if (!nextStatus || nextStatus === ticket.status) return;
    setMutating(true);
    try {
      await ticketApi.updateStatus(ticket.id, { status: nextStatus });
      addToast(`Status updated to ${formatLabel(nextStatus)}.`, "success");
      await loadAll();
    } catch (err) {
      addToast(err.message, "error");
    } finally {
      setMutating(false);
    }
  };

  const handlePriorityChange = async (e) => {
    const nextPriority = e.target.value;
    if (!nextPriority || nextPriority === ticket.priority) return;
    setMutating(true);
    try {
      await ticketApi.update(ticket.id, { priority: nextPriority });
      addToast(`Priority updated to ${formatLabel(nextPriority)}.`, "success");
      await loadAll();
    } catch (err) {
      addToast(err.message, "error");
    } finally {
      setMutating(false);
    }
  };

  const handleCategoryChange = async (e) => {
    const nextCategory = Number(e.target.value);
    if (!nextCategory || nextCategory === ticket.category_id) return;
    setMutating(true);
    try {
      await ticketApi.update(ticket.id, { category_id: nextCategory });
      addToast("Category updated.", "success");
      await loadAll();
    } catch (err) {
      addToast(err.message, "error");
    } finally {
      setMutating(false);
    }
  };

  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!replyBody.trim()) return;
    setSending(true);
    try {
      await ticketApi.addMessage(ticket.id, {
        body: replyBody.trim(),
        is_internal: isStaff && composerMode === "internal",
      });
      setReplyBody("");
      addToast(
        composerMode === "internal" ? "Internal note saved." : "Reply posted.",
        "success"
      );
      await loadAll();
    } catch (err) {
      addToast(err.message, "error");
    } finally {
      setSending(false);
    }
  };

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      await ticketApi.uploadAttachment(ticket.id, file);
      addToast(`Uploaded ${file.name}.`, "success");
      await loadAll();
    } catch (err) {
      addToast(err.message, "error");
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  const handleDownload = async (attachment) => {
    try {
      await ticketApi.downloadAttachment(
        ticket.id,
        attachment.id,
        attachment.original_filename
      );
    } catch (err) {
      addToast(err.message, "error");
    }
  };

  const handleReopenSubmit = async () => {
    setMutating(true);
    try {
      await ticketApi.reopen(ticket.id, reopenReason.trim() || undefined);
      setReopenModalOpen(false);
      setReopenReason("");
      addToast("Ticket reopened.", "success");
      await loadAll();
    } catch (err) {
      addToast(err.message, "error");
    } finally {
      setMutating(false);
    }
  };

  if (loading) {
    return (
      <AppShell title="Ticket Detail">
        <LoadingState message="Loading ticket details..." />
      </AppShell>
    );
  }

  if (error || !ticket) {
    return (
      <AppShell title="Ticket Detail">
        <button type="button" className="btn btn-ghost btn-sm" onClick={handleBack} style={{ marginBottom: 12 }}>
          <ArrowLeft size={14} /> Back to tickets
        </button>
        <div className="card">
          <ErrorState
            message={error || "Ticket not found."}
            onRetry={() => navigate(getHomePathForRole(user?.role))}
          />
        </div>
      </AppShell>
    );
  }

  const canReply =
    (user.role === "CUSTOMER" && ticket.customer_id === user.id && ticket.status !== "CLOSED") ||
    isAdmin ||
    isAgentAssignedToMe;

  const canUpload =
    (user.role === "CUSTOMER" && ticket.customer_id === user.id) ||
    isAdmin ||
    isAgentAssignedToMe;

  return (
    <AppShell title={ticket.ticket_number}>
      <div style={{ marginBottom: 14, display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 10 }}>
        <button type="button" className="btn btn-ghost btn-sm" onClick={handleBack}>
          <ArrowLeft size={14} /> Back to tickets
        </button>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          {user.role === "AGENT" && !ticket.assigned_agent_id && ticket.status !== "CLOSED" && (
            <button
              type="button"
              className="btn btn-primary btn-sm"
              onClick={handleAcceptTicket}
              disabled={mutating}
            >
              Accept ticket
            </button>
          )}
          {ticket.status === "RESOLVED" && (user.role === "CUSTOMER" || canModifyWorkflow) && (
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => setReopenModalOpen(true)}
              disabled={mutating}
            >
              <RotateCcw size={14} /> Reopen ticket
            </button>
          )}
        </div>
      </div>

      <div className="ticket-detail-grid">
        {/* Left column: Subject + description + conversation */}
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          <section className="card">
            <div className="card-body">
              <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap", marginBottom: 10 }}>
                <span className="mono">{ticket.ticket_number}</span>
                <StatusBadge status={ticket.status} />
                <PriorityBadge priority={ticket.priority} />
                {ticket.is_overdue && (
                  <span className="badge badge-red">
                    <AlertTriangle size={11} /> Overdue SLA
                  </span>
                )}
              </div>
              <h1 style={{ margin: "0 0 10px", fontSize: 19, fontWeight: 600, letterSpacing: "-0.02em" }}>
                {ticket.subject}
              </h1>
              <p style={{ margin: 0, whiteSpace: "pre-wrap", color: "var(--text-secondary)", lineHeight: 1.6 }}>
                {ticket.description}
              </p>
            </div>
          </section>

          <section className="card">
            <div className="card-header">
              <h2 className="card-title">Conversation ({messages.length})</h2>
              {isStaff && (
                <div className="tabs">
                  <button
                    type="button"
                    className={`tab-btn ${composerMode === "public" ? "active" : ""}`}
                    onClick={() => setComposerMode("public")}
                  >
                    Public Reply
                  </button>
                  <button
                    type="button"
                    className={`tab-btn ${composerMode === "internal" ? "active" : ""}`}
                    onClick={() => setComposerMode("internal")}
                  >
                    <Lock size={11} style={{ marginRight: 4, verticalAlign: "-1px" }} />
                    Internal Note
                  </button>
                </div>
              )}
            </div>
            <div className="card-body" style={{ display: "flex", flexDirection: "column", gap: 16 }}>
              {messages.length === 0 ? (
                <p style={{ margin: 0, color: "var(--text-muted)", fontSize: 13 }}>
                  No replies yet. Start the conversation below.
                </p>
              ) : (
                <div className="message-list">
                  {messages.map((msg) => (
                    <div
                      key={msg.id}
                      className={`message-item ${msg.is_internal ? "internal" : ""}`}
                    >
                      <div className="message-meta">
                        <div className="message-author">
                          <span className="avatar avatar-sm">
                            {getInitials(msg.sender?.full_name)}
                          </span>
                          <span>{msg.sender?.full_name}</span>
                          <RoleBadge role={msg.sender?.role} />
                          {msg.is_internal && (
                            <span className="badge badge-amber">
                              <Lock size={10} /> Internal Note
                            </span>
                          )}
                        </div>
                        <span className="message-time">{formatDateTime(msg.created_at)}</span>
                      </div>
                      <div className="message-body">{msg.body}</div>
                    </div>
                  ))}
                </div>
              )}

              {canReply ? (
                <form onSubmit={handleSendMessage} className="form-stack" style={{ borderTop: "1px solid var(--border-subtle)", paddingTop: 14 }}>
                  <div className="field">
                    <label htmlFor="reply-body">
                      {isStaff && composerMode === "internal"
                        ? "Internal note (visible only to staff)"
                        : "Write a reply"}
                    </label>
                    <textarea
                      id="reply-body"
                      className="textarea"
                      placeholder={
                        isStaff && composerMode === "internal"
                          ? "Add private troubleshooting context or handoff notes..."
                          : "Type your message..."
                      }
                      value={replyBody}
                      onChange={(e) => setReplyBody(e.target.value)}
                      required
                    />
                  </div>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10 }}>
                    <span style={{ fontSize: 12, color: "var(--text-muted)" }}>
                      {isStaff && composerMode === "internal"
                        ? "Hidden from customer accounts."
                        : "Visible to customer and assigned staff."}
                    </span>
                    <button
                      type="submit"
                      className="btn btn-primary btn-sm"
                      disabled={sending || !replyBody.trim()}
                    >
                      <Send size={13} />
                      {sending
                        ? "Sending..."
                        : isStaff && composerMode === "internal"
                        ? "Add Note"
                        : "Send Reply"}
                    </button>
                  </div>
                </form>
              ) : (
                <div className="alert alert-info">
                  {user.role === "AGENT" && !ticket.assigned_agent_id
                    ? "Accept this ticket above to post replies or internal notes."
                    : "This ticket is closed for new public replies."}
                </div>
              )}
            </div>
          </section>
        </div>

        {/* Right column: Controls, metadata, attachments, activity log */}
        <aside style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          <section className="card">
            <div className="card-header">
              <h2 className="card-title">Ticket Details</h2>
            </div>
            <div className="card-body">
              {canModifyWorkflow && (
                <div className="form-stack" style={{ marginBottom: 14, paddingBottom: 14, borderBottom: "1px solid var(--border-subtle)" }}>
                  <div className="field">
                    <label htmlFor="detail-status">Status</label>
                    <select
                      id="detail-status"
                      className="select select-sm"
                      value={ticket.status}
                      onChange={handleStatusChange}
                      disabled={mutating || ticket.allowed_next_statuses.length === 0}
                    >
                      <option value={ticket.status}>{formatLabel(ticket.status)}</option>
                      {ticket.allowed_next_statuses.map((st) => (
                        <option key={st} value={st}>
                          → {formatLabel(st)}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="field">
                    <label htmlFor="detail-priority">Priority</label>
                    <select
                      id="detail-priority"
                      className="select select-sm"
                      value={ticket.priority}
                      onChange={handlePriorityChange}
                      disabled={mutating || ticket.status === "CLOSED"}
                    >
                      {PRIORITIES.map((p) => (
                        <option key={p} value={p}>
                          {formatLabel(p)}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="field">
                    <label htmlFor="detail-category">Category</label>
                    <select
                      id="detail-category"
                      className="select select-sm"
                      value={ticket.category_id}
                      onChange={handleCategoryChange}
                      disabled={mutating || ticket.status === "CLOSED"}
                    >
                      {categories.map((c) => (
                        <option key={c.id} value={c.id}>
                          {c.name}
                        </option>
                      ))}
                    </select>
                  </div>

                  {isAdmin && (
                    <div className="field">
                      <label htmlFor="detail-assignee">Assigned agent</label>
                      <select
                        id="detail-assignee"
                        className="select select-sm"
                        value={ticket.assigned_agent_id || ""}
                        onChange={handleAssignChange}
                        disabled={mutating || ticket.status === "CLOSED"}
                      >
                        <option value="">Unassigned</option>
                        {agents.map((a) => (
                          <option key={a.id} value={a.id}>
                            {a.full_name} ({a.open_count} open)
                          </option>
                        ))}
                      </select>
                    </div>
                  )}
                </div>
              )}

              <div className="meta-row">
                <span className="meta-key">Customer</span>
                <span className="meta-val">{ticket.customer?.full_name}</span>
              </div>
              {isStaff && (
                <div className="meta-row">
                  <span className="meta-key">Email</span>
                  <span className="meta-val" style={{ fontSize: 12 }}>{ticket.customer?.email}</span>
                </div>
              )}
              <div className="meta-row">
                <span className="meta-key">Assignee</span>
                <span className="meta-val">
                  {ticket.assigned_agent?.full_name || "Unassigned"}
                </span>
              </div>
              <div className="meta-row">
                <span className="meta-key">Category</span>
                <span className="meta-val">{ticket.category?.name}</span>
              </div>
              <div className="meta-row">
                <span className="meta-key">SLA target</span>
                <span className="meta-val" style={{ color: ticket.is_overdue ? "var(--status-danger-text)" : undefined }}>
                  {formatDateTime(ticket.due_at)}
                </span>
              </div>
              <div className="meta-row">
                <span className="meta-key">Created</span>
                <span className="meta-val">{formatDateTime(ticket.created_at)}</span>
              </div>
              {ticket.resolved_at && (
                <div className="meta-row">
                  <span className="meta-key">Resolved</span>
                  <span className="meta-val">{formatDateTime(ticket.resolved_at)}</span>
                </div>
              )}
            </div>
          </section>

          <section className="card">
            <div className="card-header">
              <h2 className="card-title">
                Attachments ({ticket.attachments?.length || 0})
              </h2>
              {canUpload && (
                <>
                  <input
                    ref={fileInputRef}
                    type="file"
                    style={{ display: "none" }}
                    onChange={handleUpload}
                    accept=".pdf,.png,.jpg,.jpeg,.txt,.csv,.log,.docx,.xlsx"
                  />
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={() => fileInputRef.current?.click()}
                    disabled={uploading}
                  >
                    <Upload size={13} /> {uploading ? "Uploading..." : "Upload"}
                  </button>
                </>
              )}
            </div>
            <div className="card-body">
              {!ticket.attachments || ticket.attachments.length === 0 ? (
                <p style={{ margin: 0, fontSize: 12.5, color: "var(--text-muted)" }}>
                  No files attached.
                </p>
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                  {ticket.attachments.map((att) => (
                    <div key={att.id} className="attachment-row">
                      <span className="attachment-name" title={att.original_filename}>
                        <Paperclip size={13} style={{ flexShrink: 0, color: "var(--text-muted)" }} />
                        <span>{att.original_filename}</span>
                      </span>
                      <div style={{ display: "flex", alignItems: "center", gap: 6, flexShrink: 0 }}>
                        <span style={{ fontSize: 11.5, color: "var(--text-muted)" }}>
                          {formatFileSize(att.file_size_bytes)}
                        </span>
                        <button
                          type="button"
                          className="btn btn-ghost btn-sm"
                          onClick={() => handleDownload(att)}
                          title="Download"
                        >
                          <Download size={13} />
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </section>

          <section className="card">
            <div className="card-header">
              <h2 className="card-title">Activity History</h2>
            </div>
            <div className="card-body">
              {!ticket.activity_logs || ticket.activity_logs.length === 0 ? (
                <p style={{ margin: 0, fontSize: 12.5, color: "var(--text-muted)" }}>
                  No activity recorded.
                </p>
              ) : (
                <div className="activity-list">
                  {ticket.activity_logs.map((log) => (
                    <div key={log.id} className="activity-item">
                      <span className="activity-dot" />
                      <div>
                        <div style={{ color: "var(--text-primary)" }}>{log.description}</div>
                        <div className="activity-time">{formatDateTime(log.created_at)}</div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </section>
        </aside>
      </div>

      <Modal
        open={reopenModalOpen}
        title="Reopen ticket"
        onClose={() => setReopenModalOpen(false)}
        footer={
          <>
            <button type="button" className="btn btn-secondary" onClick={() => setReopenModalOpen(false)}>
              Cancel
            </button>
            <button
              type="button"
              className="btn btn-primary"
              onClick={handleReopenSubmit}
              disabled={mutating}
            >
              {mutating ? "Reopening..." : "Confirm Reopen"}
            </button>
          </>
        }
      >
        <div className="field">
          <label htmlFor="reopen-reason">Reason for reopening (optional)</label>
          <textarea
            id="reopen-reason"
            className="textarea"
            placeholder="Let us know what still needs attention..."
            value={reopenReason}
            onChange={(e) => setReopenReason(e.target.value)}
          />
        </div>
      </Modal>
    </AppShell>
  );
}
