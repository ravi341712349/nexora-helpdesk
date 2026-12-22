from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.models import Ticket
from tests.conftest import auth_headers


def _create_ticket(client: TestClient, customer, category_id: int, subject: str, priority: str = "MEDIUM") -> dict:
    res = client.post(
        "/api/v1/tickets",
        headers=auth_headers(customer),
        json={
            "subject": subject,
            "description": f"Detailed description for {subject} with reproducible steps.",
            "category_id": category_id,
            "priority": priority,
        },
    )
    assert res.status_code == 201, res.text
    return res.json()


def test_ticket_creation_generates_number_due_at_and_activity_log(client: TestClient, seeded_actors) -> None:
    cust = seeded_actors["customer_one"]
    cat = seeded_actors["cat_tech"]

    ticket = _create_ticket(client, cust, cat.id, "Production API 502 errors", "URGENT")
    assert ticket["ticket_number"].startswith("NX-")
    assert ticket["status"] == "NEW"
    assert ticket["priority"] == "URGENT"
    assert ticket["due_at"] is not None
    assert len(ticket["activity_logs"]) == 1
    assert ticket["activity_logs"][0]["action"] == "CREATED"


def test_ticket_assignment_and_lifecycle_transitions(client: TestClient, seeded_actors) -> None:
    admin = seeded_actors["admin"]
    agent1 = seeded_actors["agent_one"]
    cust = seeded_actors["customer_one"]
    cat = seeded_actors["cat_tech"]

    ticket = _create_ticket(client, cust, cat.id, "SSO login loop issue", "HIGH")
    tid = ticket["id"]

    # Invalid direct jump NEW -> CLOSED must fail
    assign_res = client.patch(
        f"/api/v1/tickets/{tid}/assign",
        headers=auth_headers(agent1),
        json={"assigned_agent_id": agent1.id},
    )
    assert assign_res.status_code == 200
    assert assign_res.json()["assigned_agent_id"] == agent1.id
    # Auto-transitioned NEW -> OPEN upon assignment
    assert assign_res.json()["status"] == "OPEN"

    bad_jump = client.patch(
        f"/api/v1/tickets/{tid}/status",
        headers=auth_headers(agent1),
        json={"status": "CLOSED"},
    )
    assert bad_jump.status_code == 400

    # Valid lifecycle: OPEN -> IN_PROGRESS -> WAITING_FOR_CUSTOMER -> RESOLVED -> CLOSED
    for next_status in ["IN_PROGRESS", "WAITING_FOR_CUSTOMER", "RESOLVED"]:
        res = client.patch(
            f"/api/v1/tickets/{tid}/status",
            headers=auth_headers(agent1),
            json={"status": next_status},
        )
        assert res.status_code == 200
        assert res.json()["status"] == next_status

    # Customer reopens eligible RESOLVED ticket
    reopen = client.post(
        f"/api/v1/tickets/{tid}/reopen",
        headers=auth_headers(cust),
        json={"reason": "Issue recurred after sign-out."},
    )
    assert reopen.status_code == 200
    assert reopen.json()["status"] == "OPEN"
    assert reopen.json()["reopened_count"] == 1

    # Re-resolve and close by admin
    assert client.patch(
        f"/api/v1/tickets/{tid}/status",
        headers=auth_headers(admin),
        json={"status": "RESOLVED"},
    ).status_code == 200
    closed = client.patch(
        f"/api/v1/tickets/{tid}/status",
        headers=auth_headers(admin),
        json={"status": "CLOSED"},
    )
    assert closed.status_code == 200
    assert closed.json()["closed_at"] is not None

    # Terminal CLOSED state rejects reopen
    assert client.post(
        f"/api/v1/tickets/{tid}/reopen",
        headers=auth_headers(cust),
        json={"reason": "Too late"},
    ).status_code == 400


def test_expired_reopen_window_rejected(client: TestClient, db_session, seeded_actors) -> None:
    cust = seeded_actors["customer_one"]
    admin = seeded_actors["admin"]
    cat = seeded_actors["cat_billing"]

    ticket = _create_ticket(client, cust, cat.id, "Old billing ticket")
    tid = ticket["id"]

    client.patch(f"/api/v1/tickets/{tid}/status", headers=auth_headers(admin), json={"status": "OPEN"})
    client.patch(f"/api/v1/tickets/{tid}/status", headers=auth_headers(admin), json={"status": "RESOLVED"})

    row = db_session.get(Ticket, tid)
    row.resolved_at = datetime.now(timezone.utc) - timedelta(days=30)
    db_session.commit()

    res = client.post(
        f"/api/v1/tickets/{tid}/reopen",
        headers=auth_headers(cust),
        json={"reason": "Reopening late"},
    )
    assert res.status_code == 400


def test_server_side_filtering_search_sorting_and_pagination(client: TestClient, seeded_actors) -> None:
    admin = seeded_actors["admin"]
    cust = seeded_actors["customer_one"]
    cat_tech = seeded_actors["cat_tech"]
    cat_bill = seeded_actors["cat_billing"]

    _create_ticket(client, cust, cat_tech.id, "Alpha webhook outage", "URGENT")
    _create_ticket(client, cust, cat_tech.id, "Beta API latency", "HIGH")
    _create_ticket(client, cust, cat_bill.id, "Gamma invoice discrepancy", "LOW")

    # Search by subject
    s_res = client.get("/api/v1/tickets?search=webhook", headers=auth_headers(admin))
    assert s_res.status_code == 200
    assert s_res.json()["meta"]["total"] == 1
    assert "webhook" in s_res.json()["items"][0]["subject"].lower()

    # Filter by category and priority
    f_res = client.get(
        f"/api/v1/tickets?category_id={cat_bill.id}&priority=LOW",
        headers=auth_headers(admin),
    )
    assert f_res.status_code == 200
    assert f_res.json()["meta"]["total"] == 1

    # Pagination
    p1 = client.get("/api/v1/tickets?page=1&page_size=2", headers=auth_headers(admin))
    p2 = client.get("/api/v1/tickets?page=2&page_size=2", headers=auth_headers(admin))
    assert p1.status_code == 200 and len(p1.json()["items"]) == 2
    assert p2.status_code == 200 and len(p2.json()["items"]) == 1
    assert p1.json()["meta"]["total_pages"] == 2
