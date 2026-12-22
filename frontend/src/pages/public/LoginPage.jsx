import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ShieldCheck } from "lucide-react";
import { useAuth } from "../../context/AuthContext.jsx";
import { getHomePathForRole } from "../../utils/format.js";

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    if (!email.trim() || !password) {
      setError("Please enter both your email address and password.");
      return;
    }
    setSubmitting(true);
    try {
      const user = await login(email.trim(), password);
      navigate(getHomePathForRole(user.role), { replace: true });
    } catch (err) {
      setError(err.message || "Unable to sign in.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="auth-header">
          <span className="brand-mark">
            <span className="brand-icon">
              <ShieldCheck size={15} />
            </span>
            Nexora
          </span>
          <h1>Sign in to your workspace</h1>
          <p>Enterprise helpdesk and ticket resolution platform.</p>
        </div>

        <form className="form-stack" onSubmit={handleSubmit} noValidate>
          {error && <div className="alert alert-error">{error}</div>}

          <div className="field">
            <label htmlFor="login-email">Work email</label>
            <input
              id="login-email"
              type="email"
              className="input"
              placeholder="name@company.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete="email"
              required
            />
          </div>

          <div className="field">
            <label htmlFor="login-password">Password</label>
            <input
              id="login-password"
              type="password"
              className="input"
              placeholder="Enter your password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              required
            />
          </div>

          <button
            type="submit"
            className="btn btn-primary btn-lg btn-full"
            disabled={submitting}
            style={{ marginTop: 4 }}
          >
            {submitting ? "Signing in..." : "Sign in"}
          </button>
        </form>

        <div className="auth-footer">
          Need a customer account? <Link to="/register">Create account</Link>
        </div>

        <div className="demo-box">
          <strong style={{ display: "block", marginBottom: 4, color: "var(--text-primary)" }}>
            Seeded demo accounts
          </strong>
          <div>Admin: <code>admin@nexora.io</code> / <code>Admin1234!</code></div>
          <div>Agent: <code>marcus.chen@nexora.io</code> / <code>Agent1234!</code></div>
          <div>Customer: <code>david.kim@acmecorp.com</code> / <code>Customer1234!</code></div>
        </div>
      </div>
    </div>
  );
}
