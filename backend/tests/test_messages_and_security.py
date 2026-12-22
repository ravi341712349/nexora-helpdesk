from fastapi.testclient import TestClient

from tests.conftest import auth_headers


def _create_ticket(client: TestClient, customer, category_id: int, subject: str = "Security test ticket") -> dict:
    res = client.post(
        "/api/v1/tickets",
        headers=auth_headers(customer),
        json={
            "subject": subject,
            "description": "Testing authorization boundaries and internal notes.",
            "category_id": category_id,
            "priority": "HIGH",
        },
    )
    assert res.status_code == 201
    return res.json()


def test_customer_cannot_access_other_customers_tickets(client: TestClient, seeded_actors) -> None:
    cust1 = seeded_actors["customer_one"]
    cust2 = seeded_actors["customer_two"]
    cat = seeded_actors["cat_tech"]

    ticket = _create_ticket(client, cust1, cat.id, "Customer 1 private ticket")
    tid = ticket["id"]

    # Customer 2 denied view, messages, reply, reopen
    assert client.get(f"/api/v1/tickets/{tid}", headers=auth_headers(cust2)).status_code == 403
    assert client.get(f"/api/v1/tickets/{tid}/messages", headers=auth_headers(cust2)).status_code == 403
    assert client.post(
        f"/api/v1/tickets/{tid}/messages",
        headers=auth_headers(cust2),
        json={"body": "Sneaky reply"},
    ).status_code == 403

    # Customer 2 listing only shows their own tickets
    listing = client.get("/api/v1/tickets", headers=auth_headers(cust2))
    assert listing.status_code == 200
    assert listing.json()["meta"]["total"] == 0


def test_agent_cannot_modify_ticket_assigned_to_another_agent(client: TestClient, seeded_actors) -> None:
    admin = seeded_actors["admin"]
    agent1 = seeded_actors["agent_one"]
    agent2 = seeded_actors["agent_two"]
    cust = seeded_actors["customer_one"]
    cat = seeded_actors["cat_tech"]

    ticket = _create_ticket(client, cust, cat.id)
    tid = ticket["id"]

    # Admin assigns to Agent 1
    client.patch(
        f"/api/v1/tickets/{tid}/assign",
        headers=auth_headers(admin),
        json={"assigned_agent_id": agent1.id},
    )

    # Agent 2 cannot view, reassign, update status, or post message
    assert client.get(f"/api/v1/tickets/{tid}", headers=auth_headers(agent2)).status_code == 403
    assert client.patch(
        f"/api/v1/tickets/{tid}/assign",
        headers=auth_headers(agent2),
        json={"assigned_agent_id": agent2.id},
    ).status_code == 403
    assert client.patch(
        f"/api/v1/tickets/{tid}/status",
        headers=auth_headers(agent2),
        json={"status": "IN_PROGRESS"},
    ).status_code == 403
    assert client.post(
        f"/api/v1/tickets/{tid}/messages",
        headers=auth_headers(agent2),
        json={"body": "Unauthorized agent reply"},
    ).status_code == 403


def test_internal_notes_strictly_hidden_from_customers(client: TestClient, seeded_actors) -> None:
    admin = seeded_actors["admin"]
    agent1 = seeded_actors["agent_one"]
    cust = seeded_actors["customer_one"]
    cat = seeded_actors["cat_tech"]

    ticket = _create_ticket(client, cust, cat.id)
    tid = ticket["id"]

    client.patch(
        f"/api/v1/tickets/{tid}/assign",
        headers=auth_headers(admin),
        json={"assigned_agent_id": agent1.id},
    )

    # Customer cannot create internal note
    assert client.post(
        f"/api/v1/tickets/{tid}/messages",
        headers=auth_headers(cust),
        json={"body": "Trying to post internal", "is_internal": True},
    ).status_code == 403

    # Agent posts public reply and internal note
    assert client.post(
        f"/api/v1/tickets/{tid}/messages",
        headers=auth_headers(agent1),
        json={"body": "Public agent response", "is_internal": False},
    ).status_code == 201
    assert client.post(
        f"/api/v1/tickets/{tid}/messages",
        headers=auth_headers(agent1),
        json={"body": "SECRET internal escalation note", "is_internal": True},
    ).status_code == 201

    # Staff sees both
    staff_msgs = client.get(f"/api/v1/tickets/{tid}/messages", headers=auth_headers(agent1)).json()
    assert len(staff_msgs) == 2

    # Customer sees ONLY public message and NO internal note activity entry
    cust_msgs = client.get(f"/api/v1/tickets/{tid}/messages", headers=auth_headers(cust)).json()
    assert len(cust_msgs) == 1
    assert cust_msgs[0]["body"] == "Public agent response"
    assert cust_msgs[0]["is_internal"] is False

    cust_detail = client.get(f"/api/v1/tickets/{tid}", headers=auth_headers(cust)).json()
    actions = {log["action"] for log in cust_detail["activity_logs"]}
    assert "INTERNAL_NOTE_ADDED" not in actions


def test_customer_reply_resumes_waiting_for_customer_ticket(client: TestClient, seeded_actors) -> None:
    admin = seeded_actors["admin"]
    agent = seeded_actors["agent_one"]
    cust = seeded_actors["customer_one"]
    cat = seeded_actors["cat_tech"]

    ticket = _create_ticket(client, cust, cat.id)
    tid = ticket["id"]

    client.patch(f"/api/v1/tickets/{tid}/assign", headers=auth_headers(admin), json={"assigned_agent_id": agent.id})
    client.patch(f"/api/v1/tickets/{tid}/status", headers=auth_headers(agent), json={"status": "WAITING_FOR_CUSTOMER"})

    reply = client.post(
        f"/api/v1/tickets/{tid}/messages",
        headers=auth_headers(cust),
        json={"body": "Here is the requested log detail."},
    )
    assert reply.status_code == 201

    updated = client.get(f"/api/v1/tickets/{tid}", headers=auth_headers(cust)).json()
    assert updated["status"] == "IN_PROGRESS"


def test_attachment_validation_and_authorization(client: TestClient, seeded_actors) -> None:
    cust1 = seeded_actors["customer_one"]
    cust2 = seeded_actors["customer_two"]
    cat = seeded_actors["cat_tech"]

    ticket = _create_ticket(client, cust1, cat.id)
    tid = ticket["id"]

    # Blocked executable extension
    bad = client.post(
        f"/api/v1/tickets/{tid}/attachments",
        headers=auth_headers(cust1),
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert bad.status_code == 400

    # Valid upload
    ok = client.post(
        f"/api/v1/tickets/{tid}/attachments",
        headers=auth_headers(cust1),
        files={"file": ("error.log", b"2026-12-23 ERROR timeout", "text/plain")},
    )
    assert ok.status_code == 201
    att_id = ok.json()["id"]

    # Owner can download
    dl_ok = client.get(
        f"/api/v1/tickets/{tid}/attachments/{att_id}/download",
        headers=auth_headers(cust1),
    )
    assert dl_ok.status_code == 200
    assert b"ERROR timeout" in dl_ok.content

    # Other customer blocked from downloading
    dl_blocked = client.get(
        f"/api/v1/tickets/{tid}/attachments/{att_id}/download",
        headers=auth_headers(cust2),
    )
    assert dl_blocked.status_code == 403
