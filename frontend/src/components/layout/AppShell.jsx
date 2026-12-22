import React, { useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  BarChart3,
  FolderKanban,
  Headphones,
  Inbox,
  LayoutDashboard,
  LogOut,
  Menu,
  PlusCircle,
  ShieldCheck,
  Ticket,
  UserCircle,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext.jsx";
import { formatLabel, getInitials } from "../../utils/format.js";

function getNavSections(role) {
  if (role === "ADMIN") {
    return [
      {
        label: "Overview",
        items: [
          { to: "/admin", icon: LayoutDashboard, text: "Dashboard", end: true },
          { to: "/admin/tickets", icon: Ticket, text: "All Tickets" },
          { to: "/admin/analytics", icon: BarChart3, text: "Analytics" },
        ],
      },
      {
        label: "Administration",
        items: [
          { to: "/admin/agents", icon: Headphones, text: "Support Agents" },
          { to: "/admin/users", icon: Users, text: "Users" },
          { to: "/admin/categories", icon: FolderKanban, text: "Categories" },
        ],
      },
      {
        label: "Account",
        items: [{ to: "/profile", icon: UserCircle, text: "Profile" }],
      },
    ];
  }

  if (role === "AGENT") {
    return [
      {
        label: "Workspace",
        items: [
          { to: "/agent", icon: LayoutDashboard, text: "Dashboard", end: true },
          { to: "/agent/tickets", icon: Inbox, text: "Ticket Queue" },
        ],
      },
      {
        label: "Account",
        items: [{ to: "/profile", icon: UserCircle, text: "Profile" }],
      },
    ];
  }

  return [
    {
      label: "Support",
      items: [
        { to: "/customer", icon: LayoutDashboard, text: "Dashboard", end: true },
        { to: "/customer/tickets", icon: Ticket, text: "My Tickets" },
        { to: "/customer/tickets/new", icon: PlusCircle, text: "New Ticket" },
      ],
    },
    {
      label: "Account",
      items: [{ to: "/profile", icon: UserCircle, text: "Profile" }],
    },
  ];
}

export function AppShell({ title, children }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const sections = getNavSections(user?.role);

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <div className="app-shell">
      <div
        className={`sidebar-backdrop ${sidebarOpen ? "open" : ""}`}
        onClick={() => setSidebarOpen(false)}
      />

      <aside className={`sidebar ${sidebarOpen ? "open" : ""}`}>
        <div className="sidebar-brand">
          <span className="brand-mark">
            <span className="brand-icon">
              <ShieldCheck size={15} />
            </span>
            Nexora
          </span>
          <button
            type="button"
            className="btn btn-ghost btn-sm mobile-menu-btn"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close navigation"
          >
            <X size={16} />
          </button>
        </div>

        <nav className="sidebar-nav" aria-label="Main navigation">
          {sections.map((section) => (
            <div key={section.label}>
              <div className="sidebar-section-label">{section.label}</div>
              {section.items.map(({ to, icon: Icon, text, end }) => (
                <NavLink
                  key={to}
                  to={to}
                  end={end}
                  onClick={() => setSidebarOpen(false)}
                  className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
                >
                  <Icon size={16} strokeWidth={1.9} />
                  <span>{text}</span>
                </NavLink>
              ))}
            </div>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="user-chip">
            <span className="avatar">{getInitials(user?.full_name)}</span>
            <div className="user-chip-info">
              <div className="user-chip-name">{user?.full_name}</div>
              <div className="user-chip-role">{formatLabel(user?.role)}</div>
            </div>
          </div>
          <button
            type="button"
            className="btn btn-secondary btn-sm btn-full"
            onClick={handleLogout}
          >
            <LogOut size={14} />
            Sign out
          </button>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button
              type="button"
              className="btn btn-ghost btn-sm mobile-menu-btn"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open navigation"
            >
              <Menu size={18} />
            </button>
            <span className="topbar-title">{title}</span>
          </div>
          <span style={{ fontSize: 12.5, color: "var(--text-muted)" }}>
            {user?.department || user?.email}
          </span>
        </header>
        <main className="page-content">{children}</main>
      </div>
    </div>
  );
}
