import React from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./context/AuthContext.jsx";
import { ProtectedRoute } from "./routes/ProtectedRoute.jsx";
import { getHomePathForRole } from "./utils/format.js";

import { LoginPage } from "./pages/public/LoginPage.jsx";
import { RegisterPage } from "./pages/public/RegisterPage.jsx";
import { ProfilePage } from "./pages/shared/ProfilePage.jsx";
import { TicketDetailPage } from "./pages/shared/TicketDetailPage.jsx";

import { CustomerDashboardPage } from "./pages/customer/CustomerDashboardPage.jsx";
import { MyTicketsPage } from "./pages/customer/MyTicketsPage.jsx";
import { CreateTicketPage } from "./pages/customer/CreateTicketPage.jsx";

import { AgentDashboardPage } from "./pages/agent/AgentDashboardPage.jsx";
import { AgentQueuePage } from "./pages/agent/AgentQueuePage.jsx";

import { AdminDashboardPage } from "./pages/admin/AdminDashboardPage.jsx";
import { AdminTicketsPage } from "./pages/admin/AdminTicketsPage.jsx";
import { AdminAgentsPage } from "./pages/admin/AdminAgentsPage.jsx";
import { AdminUsersPage } from "./pages/admin/AdminUsersPage.jsx";
import { AdminCategoriesPage } from "./pages/admin/AdminCategoriesPage.jsx";
import { AdminAnalyticsPage } from "./pages/admin/AdminAnalyticsPage.jsx";

function RootRedirect() {
  const { user, loading } = useAuth();
  if (loading) return null;
  if (!user) return <Navigate to="/login" replace />;
  return <Navigate to={getHomePathForRole(user.role)} replace />;
}

export default function App() {
  return (
    <Routes>
      {/* Public */}
      <Route path="/" element={<RootRedirect />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />

      {/* Shared authenticated */}
      <Route
        path="/profile"
        element={
          <ProtectedRoute allowedRoles={["ADMIN", "AGENT", "CUSTOMER"]}>
            <ProfilePage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/tickets/:ticketId"
        element={
          <ProtectedRoute allowedRoles={["ADMIN", "AGENT", "CUSTOMER"]}>
            <TicketDetailPage />
          </ProtectedRoute>
        }
      />

      {/* Customer */}
      <Route
        path="/customer"
        element={
          <ProtectedRoute allowedRoles={["CUSTOMER"]}>
            <CustomerDashboardPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/customer/tickets"
        element={
          <ProtectedRoute allowedRoles={["CUSTOMER"]}>
            <MyTicketsPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/customer/tickets/new"
        element={
          <ProtectedRoute allowedRoles={["CUSTOMER"]}>
            <CreateTicketPage />
          </ProtectedRoute>
        }
      />

      {/* Agent */}
      <Route
        path="/agent"
        element={
          <ProtectedRoute allowedRoles={["AGENT", "ADMIN"]}>
            <AgentDashboardPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/agent/tickets"
        element={
          <ProtectedRoute allowedRoles={["AGENT", "ADMIN"]}>
            <AgentQueuePage />
          </ProtectedRoute>
        }
      />

      {/* Admin */}
      <Route
        path="/admin"
        element={
          <ProtectedRoute allowedRoles={["ADMIN"]}>
            <AdminDashboardPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/tickets"
        element={
          <ProtectedRoute allowedRoles={["ADMIN"]}>
            <AdminTicketsPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/agents"
        element={
          <ProtectedRoute allowedRoles={["ADMIN"]}>
            <AdminAgentsPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/users"
        element={
          <ProtectedRoute allowedRoles={["ADMIN"]}>
            <AdminUsersPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/categories"
        element={
          <ProtectedRoute allowedRoles={["ADMIN"]}>
            <AdminCategoriesPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/admin/analytics"
        element={
          <ProtectedRoute allowedRoles={["ADMIN"]}>
            <AdminAnalyticsPage />
          </ProtectedRoute>
        }
      />

      {/* Fallback */}
      <Route path="*" element={<RootRedirect />} />
    </Routes>
  );
}
