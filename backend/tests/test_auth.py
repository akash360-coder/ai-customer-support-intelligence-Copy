from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
import pytest

from app.core.security import hash_password, verify_password


@pytest.mark.asyncio
async def test_registration_and_duplicate_email(client):
    payload = {
        "full_name": "New Customer",
        "email": "customer@example.com",
        "password": "CustomerPass1!",
    }
    first = await client.post("/api/v1/auth/register", json=payload)
    duplicate = await client.post("/api/v1/auth/register", json=payload)

    assert first.status_code == 201
    assert first.json()["role"] == "CUSTOMER"
    assert "password_hash" not in first.json()
    assert duplicate.status_code == 409


@pytest.mark.asyncio
async def test_login_and_incorrect_password(client):
    await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Login Customer",
            "email": "login@example.com",
            "password": "LoginPassword1!",
        },
    )
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "login@example.com", "password": "LoginPassword1!"},
    )
    incorrect = await client.post(
        "/api/v1/auth/login",
        json={"email": "login@example.com", "password": "WrongPassword1!"},
    )

    assert login.status_code == 200
    assert login.json()["access_token"]
    assert incorrect.status_code == 401


@pytest.mark.asyncio
async def test_invalid_and_expired_jwt(client):
    invalid = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer not-a-jwt"},
    )
    expired = jwt.encode(
        {
            "sub": str(uuid4()),
            "role": "ADMIN",
            "iat": datetime.now(UTC) - timedelta(minutes=40),
            "exp": datetime.now(UTC) - timedelta(minutes=10),
        },
        "test-only-secret-key-with-at-least-32-characters",
        algorithm="HS256",
    )
    expired_response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired}"},
    )

    assert invalid.status_code == 401
    assert expired_response.status_code == 401


@pytest.mark.asyncio
async def test_password_change_and_hash_verification(client):
    await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Password User",
            "email": "password@example.com",
            "password": "OldPassword1!",
        },
    )
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "password@example.com", "password": "OldPassword1!"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    changed = await client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={
            "current_password": "OldPassword1!",
            "new_password": "NewPassword2!",
        },
    )
    old_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "password@example.com", "password": "OldPassword1!"},
    )
    new_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "password@example.com", "password": "NewPassword2!"},
    )

    assert changed.status_code == 204
    assert old_login.status_code == 401
    assert new_login.status_code == 200
    new_hash = hash_password("SeparatePassword3!")
    assert new_hash != "SeparatePassword3!"
    assert verify_password("SeparatePassword3!", new_hash) is True
    assert verify_password("WrongPassword3!", new_hash) is False


@pytest.mark.asyncio
async def test_admin_can_manage_users(client):
    created = await client.post(
        "/api/v1/users",
        json={
            "full_name": "Managed Agent",
            "email": "agent@example.com",
            "password": "AgentPassword1!",
            "role": "SUPPORT_AGENT",
        },
    )
    assert created.status_code == 201

    listed = await client.get("/api/v1/users")
    assert listed.status_code == 200
    assert any(user["email"] == "agent@example.com" for user in listed.json())


@pytest.mark.asyncio
async def test_unauthorized_user_management(client):
    await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Regular Customer",
            "email": "regular@example.com",
            "password": "RegularPass1!",
        },
    )
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "regular@example.com", "password": "RegularPass1!"},
    )
    response = await client.get(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_inactive_account_rejection(client):
    admin_created = await client.post(
        "/api/v1/users",
        json={
            "full_name": "Inactive Agent",
            "email": "inactive@example.com",
            "password": "InactivePass1!",
            "role": "SUPPORT_AGENT",
            "is_active": False,
        },
    )
    assert admin_created.status_code == 201

    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "inactive@example.com", "password": "InactivePass1!"},
    )
    assert login.status_code == 401


@pytest.mark.asyncio
async def test_support_agent_cannot_manage_users(client):
    agent_created = await client.post(
        "/api/v1/users",
        json={
            "full_name": "Blocked Agent",
            "email": "blocked-agent@example.com",
            "password": "BlockedAgent1!",
            "role": "SUPPORT_AGENT",
        },
    )
    assert agent_created.status_code == 201
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "blocked-agent@example.com", "password": "BlockedAgent1!"},
    )
    response = await client.get(
        "/api/v1/users",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_team_lead_can_manage_team_ticket_and_not_other_team(client, test_session):
    team = await client.post(
        "/api/v1/teams",
        json={"name": "Tier One", "description": "First-line support"},
    )
    other_team = await client.post(
        "/api/v1/teams",
        json={"name": "Tier Two", "description": "Second-line support"},
    )
    team_id = team.json()["id"]
    other_team_id = other_team.json()["id"]

    lead = await client.post(
        "/api/v1/users",
        json={
            "full_name": "Team Lead",
            "email": "team-lead@example.com",
            "password": "TeamLeadPass1!",
            "role": "TEAM_LEAD",
            "support_team_id": team_id,
        },
    )
    assert lead.status_code == 201
    lead_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "team-lead@example.com", "password": "TeamLeadPass1!"},
    )
    lead_headers = {
        "Authorization": f"Bearer {lead_login.json()['access_token']}",
    }

    own_ticket = await client.post(
        "/api/v1/tickets",
        json={
            "subject": "Team ticket",
            "description": "Ticket for Tier One.",
            "customer_name": "Team Customer",
            "customer_email": "team@example.com",
            "assigned_team_id": team_id,
        },
    )
    other_ticket = await client.post(
        "/api/v1/tickets",
        json={
            "subject": "Other team ticket",
            "description": "Ticket for Tier Two.",
            "customer_name": "Other Customer",
            "customer_email": "other@example.com",
            "assigned_team_id": other_team_id,
        },
    )

    own_response = await client.patch(
        f"/api/v1/tickets/{own_ticket.json()['id']}",
        headers=lead_headers,
        json={"status": "IN_PROGRESS"},
    )
    other_response = await client.get(
        f"/api/v1/tickets/{other_ticket.json()['id']}",
        headers=lead_headers,
    )

    assert own_response.status_code == 200
    assert own_response.json()["status"] == "IN_PROGRESS"
    assert other_response.status_code == 403


@pytest.mark.asyncio
async def test_support_agent_ticket_permissions(client):
    agent = await client.post(
        "/api/v1/users",
        json={
            "full_name": "Assigned Agent",
            "email": "assigned-agent@example.com",
            "password": "AssignedAgent1!",
            "role": "SUPPORT_AGENT",
        },
    )
    agent_id = agent.json()["id"]
    login = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "assigned-agent@example.com",
            "password": "AssignedAgent1!",
        },
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    assigned = await client.post(
        "/api/v1/tickets",
        json={
            "subject": "Assigned ticket",
            "description": "This ticket is assigned to the agent.",
            "customer_name": "Agent Customer",
            "customer_email": "agent-customer@example.com",
            "assigned_user_id": agent_id,
        },
    )
    assigned_response = await client.get(
        f"/api/v1/tickets/{assigned.json()['id']}",
        headers=headers,
    )
    update_response = await client.patch(
        f"/api/v1/tickets/{assigned.json()['id']}",
        headers=headers,
        json={"status": "WAITING_FOR_CUSTOMER"},
    )
    assignment_response = await client.patch(
        f"/api/v1/tickets/{assigned.json()['id']}",
        headers=headers,
        json={"assigned_user_id": None},
    )

    assert assigned_response.status_code == 200
    assert update_response.status_code == 200
    assert assignment_response.status_code == 403


@pytest.mark.asyncio
async def test_team_lead_cannot_create_ticket_for_another_team(client):
    own_team = await client.post("/api/v1/teams", json={"name": "Lead Own Team"})
    other_team = await client.post("/api/v1/teams", json={"name": "Lead Other Team"})
    lead = await client.post(
        "/api/v1/users",
        json={
            "full_name": "Assignment Lead",
            "email": "assignment-lead@example.com",
            "password": "AssignmentLead1!",
            "role": "TEAM_LEAD",
            "support_team_id": own_team.json()["id"],
        },
    )
    assert lead.status_code == 201
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "assignment-lead@example.com", "password": "AssignmentLead1!"},
    )

    response = await client.post(
        "/api/v1/tickets",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        json={
            "subject": "Out of team",
            "description": "This ticket targets another team.",
            "customer_name": "Customer",
            "customer_email": "customer@example.com",
            "assigned_team_id": other_team.json()["id"],
        },
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_user_email_update_rejects_duplicate_without_changing_user(client):
    first = await client.post(
        "/api/v1/users",
        json={
            "full_name": "First User",
            "email": "first-user@example.com",
            "password": "FirstUserPass1!",
            "role": "SUPPORT_AGENT",
        },
    )
    second = await client.post(
        "/api/v1/users",
        json={
            "full_name": "Second User",
            "email": "second-user@example.com",
            "password": "SecondUserPass1!",
            "role": "SUPPORT_AGENT",
        },
    )

    response = await client.patch(
        f"/api/v1/users/{second.json()['id']}",
        json={
            "full_name": "Changed Name",
            "email": "FIRST-USER@EXAMPLE.COM",
        },
    )
    unchanged = await client.get(f"/api/v1/users/{second.json()['id']}")

    assert first.status_code == 201
    assert second.status_code == 201
    assert response.status_code == 409
    assert unchanged.json()["full_name"] == "Second User"
    assert unchanged.json()["email"] == "second-user@example.com"


@pytest.mark.asyncio
async def test_validation_errors_do_not_echo_submitted_password(client):
    sensitive_value = "SensitivePasswordValue-" + ("x" * 130)
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "invalid@example.com", "password": sensitive_value},
    )

    assert response.status_code == 422
    assert sensitive_value not in response.text
    assert '"input"' not in response.text


