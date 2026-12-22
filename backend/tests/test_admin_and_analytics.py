from fastapi.testclient import TestClient

from tests.conftest import auth_headers


def test_admin_dashboard_analytics_and_management(client: TestClient, seeded_actors) -> None:
    admin = seeded_actors["admin"]
    cust = seeded_actors["customer_one"]
    cat = seeded_actors["cat_tech"]

    # Create a new agent
    agent_res = client.post(
        "/api/v1/admin/agents",
        headers=auth_headers(admin),
        json={
            "full_name": "New Support Agent",
            "email": "new.agent@test.io",
            "password": "AgentPassword9",
            "department": "Enterprise Desk",
        },
    )
    assert agent_res.status_code == 201
    new_agent_id = agent_res.json()["id"]
    assert agent_res.json()["role"] == "AGENT"

    # Create a ticket & assign to new agent & resolve
    t_res = client.post(
        "/api/v1/tickets",
        headers=auth_headers(cust),
        json={
            "subject": "Analytics verification ticket",
            "description": "Verifying real database aggregation metrics.",
            "category_id": cat.id,
            "priority": "HIGH",
        },
    )
    assert t_res.status_code == 201
    tid = t_res.json()["id"]

    client.patch(
        f"/api/v1/tickets/{tid}/assign",
        headers=auth_headers(admin),
        json={"assigned_agent_id": new_agent_id},
    )
    client.patch(
        f"/api/v1/tickets/{tid}/status",
        headers=auth_headers(admin),
        json={"status": "RESOLVED"},
    )

    dash = client.get("/api/v1/admin/dashboard", headers=auth_headers(admin))
    assert dash.status_code == 200
    d_json = dash.json()
    assert d_json["total_tickets"] == 1
    assert d_json["resolved_tickets"] == 1
    assert d_json["total_agents"] == 3  # agent_one, agent_two, new_agent

    analytics = client.get("/api/v1/admin/analytics", headers=auth_headers(admin))
    assert analytics.status_code == 200
    a_json = analytics.json()
    assert a_json["sla_compliance_rate"] == 100.0
    assert len(a_json["volume_last_14_days"]) == 14

    # Category creation by admin
    cat_res = client.post(
        "/api/v1/categories",
        headers=auth_headers(admin),
        json={"name": "Integrations", "description": "Webhooks & SDKs", "default_sla_hours": 12},
    )
    assert cat_res.status_code == 201
    assert cat_res.json()["slug"] == "integrations"

    # Admin cannot self-deactivate or self-demote
    assert client.patch(
        f"/api/v1/admin/users/{admin.id}",
        headers=auth_headers(admin),
        json={"is_active": False},
    ).status_code == 403
    assert client.patch(
        f"/api/v1/admin/users/{admin.id}",
        headers=auth_headers(admin),
        json={"role": "CUSTOMER"},
    ).status_code == 403

    # Security headers present on responses
    health = client.get("/health")
    assert health.headers.get("X-Content-Type-Options") == "nosniff"
    assert health.headers.get("X-Frame-Options") == "DENY"
