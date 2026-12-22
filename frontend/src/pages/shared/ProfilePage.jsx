import React, { useState } from "react";
import { AppShell } from "../../components/layout/AppShell.jsx";
import { RoleBadge } from "../../components/ui/Badges.jsx";
import { useAuth } from "../../context/AuthContext.jsx";
import { useToast } from "../../components/feedback/Toast.jsx";
import { authApi } from "../../services/endpoints.js";
import { formatDateTime } from "../../utils/format.js";

export function ProfilePage() {
  const { user, refreshUser } = useAuth();
  const { addToast } = useToast();

  const [fullName, setFullName] = useState(user?.full_name || "");
  const [phone, setPhone] = useState(user?.phone || "");
  const [department, setDepartment] = useState(user?.department || "");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    if (fullName.trim().length < 2) {
      setError("Full name must be at least 2 characters.");
      return;
    }
    setSaving(true);
    try {
      await authApi.updateProfile({
        full_name: fullName.trim(),
        phone: phone.trim(),
        department: department.trim(),
      });
      await refreshUser();
      addToast("Profile updated successfully.", "success");
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <AppShell title="Profile">
      <div className="page-header">
        <div>
          <h1>Account Profile</h1>
          <p>Manage your contact details and inspect your workspace role.</p>
        </div>
        <RoleBadge role={user?.role} />
      </div>

      <div className="two-col-grid">
        <section className="card">
          <div className="card-header">
            <h2 className="card-title">Personal Information</h2>
          </div>
          <div className="card-body">
            <form className="form-stack" onSubmit={handleSubmit}>
              {error && <div className="alert alert-error">{error}</div>}

              <div className="field">
                <label htmlFor="prof-email">Email address</label>
                <input id="prof-email" className="input" value={user?.email || ""} disabled />
                <span className="field-hint">Email address cannot be modified.</span>
              </div>

              <div className="field">
                <label htmlFor="prof-name">Full name</label>
                <input
                  id="prof-name"
                  className="input"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  required
                />
              </div>

              <div className="field">
                <label htmlFor="prof-phone">Phone number</label>
                <input
                  id="prof-phone"
                  className="input"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="+1-415-555-0100"
                />
              </div>

              <div className="field">
                <label htmlFor="prof-dept">Organization / Department</label>
                <input
                  id="prof-dept"
                  className="input"
                  value={department}
                  onChange={(e) => setDepartment(e.target.value)}
                  placeholder="Acme Corp"
                />
              </div>

              <div>
                <button type="submit" className="btn btn-primary" disabled={saving}>
                  {saving ? "Saving..." : "Save changes"}
                </button>
              </div>
            </form>
          </div>
        </section>

        <section className="card">
          <div className="card-header">
            <h2 className="card-title">Account Details</h2>
          </div>
          <div className="card-body">
            <div className="meta-row">
              <span className="meta-key">User ID</span>
              <span className="meta-val mono">#{user?.id}</span>
            </div>
            <div className="meta-row">
              <span className="meta-key">Role</span>
              <span className="meta-val"><RoleBadge role={user?.role} /></span>
            </div>
            <div className="meta-row">
              <span className="meta-key">Status</span>
              <span className="meta-val">{user?.is_active ? "Active" : "Inactive"}</span>
            </div>
            <div className="meta-row">
              <span className="meta-key">Member since</span>
              <span className="meta-val">{formatDateTime(user?.created_at)}</span>
            </div>
            <div className="meta-row">
              <span className="meta-key">Last sign in</span>
              <span className="meta-val">{formatDateTime(user?.last_login_at)}</span>
            </div>
          </div>
        </section>
      </div>
    </AppShell>
  );
}
