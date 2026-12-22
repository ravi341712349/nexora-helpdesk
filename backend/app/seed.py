"""Idempotent database seed script for realistic Nexora enterprise data."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models import (
    ActivityAction,
    Ticket,
    TicketActivityLog,
    TicketCategory,
    TicketMessage,
    TicketPriority,
    TicketStatus,
    User,
    UserRole,
)
from app.utils.ticket_number import compute_due_at, format_ticket_number


def seed_database() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # 1. Categories
        category_specs = [
            ("Billing & Invoices", "billing-invoices", "Subscription charges, refunds, and invoice inquiries", 16),
            ("Technical Support", "technical-support", "Application errors, integrations, and API issues", 8),
            ("Account & Access", "account-access", "SSO, MFA resets, role permissions, and login issues", 6),
            ("Feature Request", "feature-request", "Product enhancement suggestions and roadmap questions", 48),
            ("Security & Compliance", "security-compliance", "SOC 2 reports, DPA requests, and security alerts", 4),
        ]
        categories: dict[str, TicketCategory] = {}
        for name, slug, desc, sla in category_specs:
            existing = db.scalar(select(TicketCategory).where(TicketCategory.slug == slug))
            if not existing:
                existing = TicketCategory(
                    name=name,
                    slug=slug,
                    description=desc,
                    default_sla_hours=sla,
                    is_active=True,
                )
                db.add(existing)
                db.flush()
            categories[slug] = existing

        # 2. Users (idempotent by email)
        user_specs = [
            ("admin@nexora.io", "Elena Rostova", UserRole.ADMIN, "Platform Operations", "+1-415-555-0100", "Admin1234!"),
            ("marcus.chen@nexora.io", "Marcus Chen", UserRole.AGENT, "Tier 2 Technical", "+1-415-555-0112", "Agent1234!"),
            ("priya.nair@nexora.io", "Priya Nair", UserRole.AGENT, "Billing & Accounts", "+1-415-555-0118", "Agent1234!"),
            ("david.kim@acmecorp.com", "David Kim", UserRole.CUSTOMER, "Acme Corp", "+1-312-555-0144", "Customer1234!"),
            ("sarah.jenkins@northstar.io", "Sarah Jenkins", UserRole.CUSTOMER, "Northstar Labs", "+1-646-555-0177", "Customer1234!"),
            ("omar.farooq@veridian.co", "Omar Farooq", UserRole.CUSTOMER, "Veridian Systems", "+1-206-555-0193", "Customer1234!"),
        ]
        users: dict[str, User] = {}
        for email, full_name, role, dept, phone, pwd in user_specs:
            existing = db.scalar(select(User).where(User.email == email))
            if not existing:
                existing = User(
                    email=email,
                    full_name=full_name,
                    role=role,
                    department=dept,
                    phone=phone,
                    password_hash=hash_password(pwd),
                    is_active=True,
                )
                db.add(existing)
                db.flush()
            users[email] = existing

        # 3. Sample Tickets (only seed if table is empty)
        existing_ticket = db.scalar(select(Ticket.id).limit(1))
        if existing_ticket is not None:
            db.commit()
            print("Database already contains tickets; skipping ticket seed.")
            return

        now = datetime.now(timezone.utc)
        sample_tickets = [
            {
                "subject": "SSO SAML assertion fails for EU workspace users",
                "description": (
                    "Users in our Frankfurt office receive an InvalidSignature error after "
                    "rotating our Okta certificate yesterday afternoon. US region logins continue "
                    "working normally. Please assist with metadata refresh."
                ),
                "customer": users["david.kim@acmecorp.com"],
                "agent": users["marcus.chen@nexora.io"],
                "category": categories["account-access"],
                "priority": TicketPriority.URGENT,
                "status": TicketStatus.IN_PROGRESS,
                "created_at": now - timedelta(hours=5),
                "messages": [
                    (users["david.kim@acmecorp.com"], False, "We attached the rotated metadata XML in our IdP portal; let us know if you need the fingerprint."),
                    (users["marcus.chen@nexora.io"], True, "Checked EU ACS logs — old thumbprint is cached in shard eu-central-1. Triggering forced cache flush now."),
                    (users["marcus.chen@nexora.io"], False, "Hi David, we confirmed the EU shard still holds the previous certificate thumbprint. Clearing cache and validating shortly."),
                ],
            },
            {
                "subject": "Duplicate annual charge on Invoice #INV-2026-4819",
                "description": (
                    "Our finance team noticed two identical $4,800 charges on December 18 for our "
                    "Enterprise Annual plan. Please verify the duplicate transaction and issue a "
                    "refund to the original Visa ending in 4421."
                ),
                "customer": users["sarah.jenkins@northstar.io"],
                "agent": users["priya.nair@nexora.io"],
                "category": categories["billing-invoices"],
                "priority": TicketPriority.HIGH,
                "status": TicketStatus.WAITING_FOR_CUSTOMER,
                "created_at": now - timedelta(days=2, hours=3),
                "messages": [
                    (users["priya.nair@nexora.io"], True, "Verified in Stripe: second charge is an authorization retry from bank timeout."),
                    (users["priya.nair@nexora.io"], False, "Hi Sarah, we confirmed the duplicate debit and initiated a refund. Could you share your AP contact email for the credit memo PDF?"),
                ],
            },
            {
                "subject": "Webhook delivery retries timing out on /events/tickets",
                "description": (
                    "Since Tuesday 14:00 UTC, roughly 12% of outbound webhook calls are timing out "
                    "at 5 seconds even though our receiver responds within 180ms locally."
                ),
                "customer": users["omar.farooq@veridian.co"],
                "agent": None,
                "category": categories["technical-support"],
                "priority": TicketPriority.HIGH,
                "status": TicketStatus.NEW,
                "created_at": now - timedelta(hours=3),
                "messages": [],
            },
            {
                "subject": "Requesting latest SOC 2 Type II bridge letter",
                "description": (
                    "As part of our annual vendor security review, could you please share the "
                    "current SOC 2 Type II report and bridge letter covering Q4 2026?"
                ),
                "customer": users["david.kim@acmecorp.com"],
                "agent": users["priya.nair@nexora.io"],
                "category": categories["security-compliance"],
                "priority": TicketPriority.MEDIUM,
                "status": TicketStatus.RESOLVED,
                "created_at": now - timedelta(days=4),
                "resolved_at": now - timedelta(days=3, hours=18),
                "messages": [
                    (users["priya.nair@nexora.io"], False, "Shared the signed SOC 2 Type II report and bridge letter via our Trust Portal. Let us know if your security team needs anything else."),
                ],
            },
            {
                "subject": "Export audit logs as CSV filtered by date range",
                "description": (
                    "Our compliance analysts would love a one-click CSV export of ticket activity "
                    "logs directly from the Analytics page with custom date range filters."
                ),
                "customer": users["sarah.jenkins@northstar.io"],
                "agent": users["marcus.chen@nexora.io"],
                "category": categories["feature-request"],
                "priority": TicketPriority.LOW,
                "status": TicketStatus.OPEN,
                "created_at": now - timedelta(days=1, hours=6),
                "messages": [
                    (users["marcus.chen@nexora.io"], False, "Thanks Sarah! Logging this with our product team for the Q1 roadmap review."),
                ],
            },
            {
                "subject": "API rate limit increase for nightly CRM sync",
                "description": (
                    "Our nightly Salesforce sync now processes 35,000 contacts and occasionally hits "
                    "the default 120 req/min burst ceiling. Requesting an increase to 300 req/min."
                ),
                "customer": users["omar.farooq@veridian.co"],
                "agent": users["marcus.chen@nexora.io"],
                "category": categories["technical-support"],
                "priority": TicketPriority.MEDIUM,
                "status": TicketStatus.CLOSED,
                "created_at": now - timedelta(days=7),
                "resolved_at": now - timedelta(days=6),
                "closed_at": now - timedelta(days=5),
                "messages": [
                    (users["marcus.chen@nexora.io"], False, "Quota updated to 300 req/min for your production API key."),
                ],
            },
        ]

        for idx, spec in enumerate(sample_tickets, start=1):
            created_at = spec["created_at"]
            due_at = compute_due_at(
                spec["priority"], spec["category"].default_sla_hours, created_at
            )
            ticket = Ticket(
                ticket_number=f"NX-TMP-{idx:05d}",
                subject=spec["subject"],
                description=spec["description"],
                customer_id=spec["customer"].id,
                assigned_agent_id=spec["agent"].id if spec["agent"] else None,
                category_id=spec["category"].id,
                priority=spec["priority"],
                status=spec["status"],
                due_at=due_at,
                resolved_at=spec.get("resolved_at"),
                closed_at=spec.get("closed_at"),
                created_at=created_at,
                updated_at=spec.get("closed_at") or spec.get("resolved_at") or created_at,
            )
            db.add(ticket)
            db.flush()
            ticket.ticket_number = format_ticket_number(ticket.id, created_at)

            db.add(
                TicketActivityLog(
                    ticket_id=ticket.id,
                    actor_id=spec["customer"].id,
                    action=ActivityAction.CREATED.value,
                    description=f"Ticket {ticket.ticket_number} created by {spec['customer'].full_name}",
                    created_at=created_at,
                )
            )
            if spec["agent"]:
                db.add(
                    TicketActivityLog(
                        ticket_id=ticket.id,
                        actor_id=users["admin@nexora.io"].id,
                        action=ActivityAction.ASSIGNED.value,
                        field_name="assigned_agent",
                        old_value="Unassigned",
                        new_value=spec["agent"].full_name,
                        description=f"Ticket assigned to {spec['agent'].full_name}",
                        created_at=created_at + timedelta(minutes=15),
                    )
                )

            for m_idx, (sender, is_internal, body) in enumerate(spec["messages"], start=1):
                msg_time = created_at + timedelta(minutes=30 * m_idx)
                db.add(
                    TicketMessage(
                        ticket_id=ticket.id,
                        sender_id=sender.id,
                        body=body,
                        is_internal=is_internal,
                        created_at=msg_time,
                    )
                )
                db.add(
                    TicketActivityLog(
                        ticket_id=ticket.id,
                        actor_id=sender.id,
                        action=(
                            ActivityAction.INTERNAL_NOTE_ADDED.value
                            if is_internal
                            else ActivityAction.REPLIED.value
                        ),
                        description=(
                            f"Internal note added by {sender.full_name}"
                            if is_internal
                            else f"Reply posted by {sender.full_name}"
                        ),
                        created_at=msg_time,
                    )
                )

        db.commit()
        print("Nexora sample data seeded successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
