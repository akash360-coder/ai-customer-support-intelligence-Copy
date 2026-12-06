import pytest

pytest_plugins = ["pytest_asyncio"]


async def customer_headers(client, full_name="Ticket Customer", email="owner@example.com"):
    password = "CustomerPassword1!"
    registered = await client.post(
        "/api/v1/auth/register",
        json={"full_name": full_name, "email": email, "password": password},
    )
    assert registered.status_code == 201
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


@pytest.fixture
def ticket_payload():
    return {
        "subject": "Cannot sign in",
        "description": "The password reset link returns an error.",
        "customer_name": "Avery Customer",
        "customer_email": "avery@example.com",
        "status": "OPEN",
        "priority": "HIGH",
        "category": "account",
    }


@pytest.mark.asyncio
async def test_create_ticket(client, ticket_payload):
    response = await client.post("/api/v1/tickets", json=ticket_payload)
    assert response.status_code == 201
    data = response.json()
    assert data["subject"] == ticket_payload["subject"]
    assert data["status"] == "OPEN"
    assert data["priority"] == "HIGH"
    assert "id" in data


@pytest.mark.asyncio
async def test_retrieve_ticket(client, ticket_payload):
    created = await client.post("/api/v1/tickets", json=ticket_payload)
    ticket_id = created.json()["id"]

    response = await client.get(f"/api/v1/tickets/{ticket_id}")

    assert response.status_code == 200
    assert response.json()["id"] == ticket_id


@pytest.mark.asyncio
async def test_list_tickets(client, ticket_payload):
    await client.post("/api/v1/tickets", json=ticket_payload)
    response = await client.get("/api/v1/tickets")
    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert len(response.json()["items"]) == 1


@pytest.mark.asyncio
async def test_update_ticket(client, ticket_payload):
    created = await client.post("/api/v1/tickets", json=ticket_payload)
    ticket_id = created.json()["id"]

    response = await client.patch(
        f"/api/v1/tickets/{ticket_id}",
        json={"status": "IN_PROGRESS", "priority": "URGENT"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "IN_PROGRESS"
    assert response.json()["priority"] == "URGENT"


@pytest.mark.asyncio
async def test_delete_ticket(client, ticket_payload):
    created = await client.post("/api/v1/tickets", json=ticket_payload)
    ticket_id = created.json()["id"]

    delete_response = await client.delete(f"/api/v1/tickets/{ticket_id}")
    get_response = await client.get(f"/api/v1/tickets/{ticket_id}")

    assert delete_response.status_code == 204
    assert get_response.status_code == 404


@pytest.mark.asyncio
async def test_invalid_ticket_data(client):
    response = await client.post(
        "/api/v1/tickets",
        json={
            "subject": "",
            "description": "",
            "customer_name": "",
            "customer_email": "invalid",
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_nonexistent_ticket(client):
    response = await client.get(
        "/api/v1/tickets/00000000-0000-0000-0000-000000000000"
    )
    assert response.status_code == 404
    assert response.json()["detail"] == "Ticket not found"


@pytest.mark.asyncio
async def test_status_validation(client, ticket_payload):
    ticket_payload["status"] = "NOT_A_STATUS"
    response = await client.post("/api/v1/tickets", json=ticket_payload)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_ticket_assignment_to_team(client, ticket_payload):
    team_response = await client.post(
        "/api/v1/teams",
        json={"name": "Billing", "description": "Billing support"},
    )
    team_id = team_response.json()["id"]
    ticket_payload["assigned_team_id"] = team_id

    response = await client.post("/api/v1/tickets", json=ticket_payload)

    assert response.status_code == 201
    assert response.json()["assigned_team_id"] == team_id


@pytest.mark.asyncio
async def test_audit_log_generation(client, ticket_payload):
    created = await client.post("/api/v1/tickets", json=ticket_payload)
    ticket_id = created.json()["id"]

    await client.patch(
        f"/api/v1/tickets/{ticket_id}",
        json={"status": "RESOLVED"},
    )
    history = await client.get(f"/api/v1/tickets/{ticket_id}/history")

    assert history.status_code == 200
    actions = [entry["action"] for entry in history.json()]
    assert "CREATED" in actions
    assert "STATUS_CHANGED" in actions


@pytest.mark.asyncio
async def test_pagination_and_filtering(client, ticket_payload):
    for index in range(3):
        payload = dict(ticket_payload)
        payload["subject"] = f"Ticket {index}"
        payload["priority"] = "HIGH" if index < 2 else "LOW"
        await client.post("/api/v1/tickets", json=payload)

    filtered = await client.get("/api/v1/tickets?priority=LOW&page=1&page_size=1")
    second_page = await client.get("/api/v1/tickets?page=2&page_size=2")

    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert len(filtered.json()["items"]) == 1
    assert second_page.status_code == 200
    assert len(second_page.json()["items"]) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "search",
    ["billing search phrase", "customer-search@example.com", "Search Customer"],
)
async def test_ticket_search_matches_description_and_customer_fields(
    client,
    ticket_payload,
    search,
):
    await client.post(
        "/api/v1/tickets",
        json={
            **ticket_payload,
            "description": "A unique billing search phrase appears here.",
            "customer_name": "Search Customer",
            "customer_email": "customer-search@example.com",
        },
    )

    response = await client.get("/api/v1/tickets", params={"search": search})

    assert response.status_code == 200
    assert response.json()["total"] == 1


@pytest.mark.asyncio
async def test_ticket_search_combines_filters_before_pagination(client, ticket_payload):
    team = await client.post("/api/v1/teams", json={"name": "Search Filter Team"})
    for index in range(4):
        await client.post(
            "/api/v1/tickets",
            json={
                **ticket_payload,
                "subject": f"Shared search result {index}",
                "description": "Contains the shared search token.",
                "priority": "HIGH" if index < 3 else "LOW",
                "status": "OPEN" if index < 3 else "RESOLVED",
                "assigned_team_id": team.json()["id"],
            },
        )

    response = await client.get(
        "/api/v1/tickets",
        params={
            "search": "shared search",
            "status": "OPEN",
            "priority": "HIGH",
            "assigned_team_id": team.json()["id"],
            "page": 2,
            "page_size": 2,
        },
    )

    assert response.status_code == 200
    assert response.json()["total"] == 3
    assert response.json()["page"] == 2
    assert len(response.json()["items"]) == 1
    assert all(
        item["status"] == "OPEN" and item["priority"] == "HIGH"
        for item in response.json()["items"]
    )


@pytest.mark.asyncio
async def test_customer_ticket_search_respects_visibility(client, ticket_payload):
    headers = await customer_headers(client, "Visible Customer", "visible@example.com")
    await client.post(
        "/api/v1/tickets",
        json={
            **ticket_payload,
            "subject": "Shared term visible",
            "customer_name": "Visible Customer",
            "customer_email": "visible@example.com",
        },
    )
    await client.post(
        "/api/v1/tickets",
        json={
            **ticket_payload,
            "subject": "Shared term private",
            "customer_name": "Other Customer",
            "customer_email": "other@example.com",
        },
    )

    response = await client.get(
        "/api/v1/tickets",
        params={"search": "Shared term"},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["customer_email"] == "visible@example.com"


@pytest.mark.asyncio
async def test_support_agent_ticket_search_respects_assignment_visibility(
    client,
    ticket_payload,
):
    agent = await client.post(
        "/api/v1/users",
        json={
            "full_name": "Search Scoped Agent",
            "email": "search-agent@example.com",
            "password": "SearchAgentPassword1!",
            "role": "SUPPORT_AGENT",
        },
    )
    login = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "search-agent@example.com",
            "password": "SearchAgentPassword1!",
        },
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    await client.post(
        "/api/v1/tickets",
        json={
            **ticket_payload,
            "subject": "Scoped search needle assigned",
            "assigned_user_id": agent.json()["id"],
        },
    )
    await client.post(
        "/api/v1/tickets",
        json={**ticket_payload, "subject": "Scoped search needle unassigned"},
    )

    response = await client.get(
        "/api/v1/tickets",
        params={"search": "Scoped search needle"},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["assigned_user_id"] == agent.json()["id"]


@pytest.mark.asyncio
async def test_ticket_creation_and_reassignment_are_audited(client, ticket_payload):
    first_team = await client.post("/api/v1/teams", json={"name": "Audit Team One"})
    second_team = await client.post("/api/v1/teams", json={"name": "Audit Team Two"})
    first_agent = await client.post(
        "/api/v1/users",
        json={
            "full_name": "Audit Agent One",
            "email": "audit-agent-one@example.com",
            "password": "AuditAgentOne1!",
            "role": "SUPPORT_AGENT",
            "support_team_id": first_team.json()["id"],
        },
    )
    second_agent = await client.post(
        "/api/v1/users",
        json={
            "full_name": "Audit Agent Two",
            "email": "audit-agent-two@example.com",
            "password": "AuditAgentTwo1!",
            "role": "SUPPORT_AGENT",
            "support_team_id": second_team.json()["id"],
        },
    )
    created = await client.post(
        "/api/v1/tickets",
        json={
            **ticket_payload,
            "assigned_team_id": first_team.json()["id"],
            "assigned_user_id": first_agent.json()["id"],
        },
    )
    reassigned = await client.patch(
        f"/api/v1/tickets/{created.json()['id']}",
        json={
            "assigned_team_id": second_team.json()["id"],
            "assigned_user_id": second_agent.json()["id"],
        },
    )
    history = await client.get(f"/api/v1/tickets/{created.json()['id']}/history")

    assert reassigned.status_code == 200
    assert reassigned.json()["assigned_user_id"] == second_agent.json()["id"]
    actions = [item["action"] for item in history.json()]
    assert "ASSIGNED" in actions
    assert actions.count("ASSIGNMENT_CHANGED") == 2


@pytest.mark.asyncio
async def test_audit_history_remains_after_ticket_deletion(client, ticket_payload):
    created = await client.post("/api/v1/tickets", json=ticket_payload)
    ticket_id = created.json()["id"]

    deleted = await client.delete(f"/api/v1/tickets/{ticket_id}")
    history = await client.get(f"/api/v1/tickets/{ticket_id}/history")

    assert deleted.status_code == 204
    assert history.status_code == 200
    assert "DELETED" in [entry["action"] for entry in history.json()]


@pytest.mark.asyncio
async def test_deleted_ticket_history_is_not_visible_to_customer(client, ticket_payload):
    headers = await customer_headers(client, "History Customer", "history@example.com")
    ticket_payload["customer_name"] = "History Customer"
    ticket_payload["customer_email"] = "history@example.com"
    created = await client.post("/api/v1/tickets", json=ticket_payload)
    ticket_id = created.json()["id"]

    deleted = await client.delete(f"/api/v1/tickets/{ticket_id}")
    history = await client.get(
        f"/api/v1/tickets/{ticket_id}/history",
        headers=headers,
    )

    assert deleted.status_code == 204
    assert history.status_code == 404


@pytest.mark.asyncio
async def test_unknown_ticket_history_is_not_found(client):
    response = await client.get(
        "/api/v1/tickets/00000000-0000-0000-0000-000000000000/history"
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_customer_can_only_create_ticket_for_own_identity(client, ticket_payload):
    headers = await customer_headers(client)
    ticket_payload.update(
        customer_name="Ticket Customer",
        customer_email="owner@example.com",
        priority="MEDIUM",
        category=None,
    )

    own_ticket = await client.post(
        "/api/v1/tickets",
        json=ticket_payload,
        headers=headers,
    )
    ticket_payload["customer_email"] = "someone-else@example.com"
    other_identity = await client.post(
        "/api/v1/tickets",
        json=ticket_payload,
        headers=headers,
    )

    assert own_ticket.status_code == 201
    assert other_identity.status_code == 403


@pytest.mark.asyncio
async def test_customer_cannot_assign_ticket_to_team(client, ticket_payload):
    headers = await customer_headers(client)
    team = await client.post("/api/v1/teams", json={"name": "Customer Queue"})
    ticket_payload.update(
        customer_name="Ticket Customer",
        customer_email="owner@example.com",
        priority="MEDIUM",
        category=None,
        assigned_team_id=team.json()["id"],
    )

    response = await client.post(
        "/api/v1/tickets",
        json=ticket_payload,
        headers=headers,
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_support_agent_cannot_assign_ticket_during_creation(client, ticket_payload):
    team = await client.post("/api/v1/teams", json={"name": "Agent Queue"})
    agent = await client.post(
        "/api/v1/users",
        json={
            "full_name": "Queue Agent",
            "email": "queue-agent@example.com",
            "password": "QueueAgentPass1!",
            "role": "SUPPORT_AGENT",
        },
    )
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "queue-agent@example.com", "password": "QueueAgentPass1!"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    ticket_payload.update(
        assigned_team_id=team.json()["id"],
        assigned_user_id=agent.json()["id"],
    )

    response = await client.post(
        "/api/v1/tickets",
        json=ticket_payload,
        headers=headers,
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_ticket_assignment_rejects_missing_inactive_and_non_support_users(
    client,
    ticket_payload,
):
    missing_user = await client.post(
        "/api/v1/tickets",
        json={**ticket_payload, "assigned_user_id": "00000000-0000-0000-0000-000000000000"},
    )
    customer = await client.post(
        "/api/v1/users",
        json={
            "full_name": "Not Support",
            "email": "not-support@example.com",
            "password": "NotSupportPass1!",
            "role": "CUSTOMER",
        },
    )
    customer_assignment = await client.post(
        "/api/v1/tickets",
        json={**ticket_payload, "assigned_user_id": customer.json()["id"]},
    )
    inactive_agent = await client.post(
        "/api/v1/users",
        json={
            "full_name": "Inactive Agent",
            "email": "inactive-assignee@example.com",
            "password": "InactiveAgent1!",
            "role": "SUPPORT_AGENT",
            "is_active": False,
        },
    )
    inactive_assignment = await client.post(
        "/api/v1/tickets",
        json={**ticket_payload, "assigned_user_id": inactive_agent.json()["id"]},
    )

    assert missing_user.status_code == 404
    assert customer_assignment.status_code == 422
    assert inactive_assignment.status_code == 422


@pytest.mark.asyncio
async def test_ticket_assignment_requires_user_to_belong_to_assigned_team(
    client,
    ticket_payload,
):
    first_team = await client.post("/api/v1/teams", json={"name": "First Queue"})
    second_team = await client.post("/api/v1/teams", json={"name": "Second Queue"})
    agent = await client.post(
        "/api/v1/users",
        json={
            "full_name": "Second Queue Agent",
            "email": "second-queue-agent@example.com",
            "password": "SecondQueueAgent1!",
            "role": "SUPPORT_AGENT",
            "support_team_id": second_team.json()["id"],
        },
    )
    created = await client.post(
        "/api/v1/tickets",
        json={
            **ticket_payload,
            "assigned_team_id": first_team.json()["id"],
            "assigned_user_id": agent.json()["id"],
        },
    )

    assert created.status_code == 422


@pytest.mark.asyncio
async def test_ticket_assignment_validation_applies_on_update(client, ticket_payload):
    first_team = await client.post("/api/v1/teams", json={"name": "Update First Queue"})
    second_team = await client.post("/api/v1/teams", json={"name": "Update Second Queue"})
    first_agent = await client.post(
        "/api/v1/users",
        json={
            "full_name": "First Queue Agent",
            "email": "update-first-agent@example.com",
            "password": "UpdateFirstAgent1!",
            "role": "SUPPORT_AGENT",
            "support_team_id": first_team.json()["id"],
        },
    )
    second_agent = await client.post(
        "/api/v1/users",
        json={
            "full_name": "Second Queue Agent",
            "email": "update-second-agent@example.com",
            "password": "UpdateSecondAgent1!",
            "role": "SUPPORT_AGENT",
            "support_team_id": second_team.json()["id"],
        },
    )
    ticket = await client.post(
        "/api/v1/tickets",
        json={**ticket_payload, "assigned_team_id": first_team.json()["id"]},
    )

    valid_assignment = await client.patch(
        f"/api/v1/tickets/{ticket.json()['id']}",
        json={"assigned_user_id": first_agent.json()["id"]},
    )
    mismatched_assignment = await client.patch(
        f"/api/v1/tickets/{ticket.json()['id']}",
        json={"assigned_user_id": second_agent.json()["id"]},
    )

    assert valid_assignment.status_code == 200
    assert mismatched_assignment.status_code == 422


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "field",
    ["subject", "description", "customer_name", "customer_email", "status", "priority"],
)
async def test_ticket_patch_rejects_null_for_non_nullable_fields(
    client,
    ticket_payload,
    field,
):
    created = await client.post("/api/v1/tickets", json=ticket_payload)
    response = await client.patch(
        f"/api/v1/tickets/{created.json()['id']}",
        json={field: None},
    )
    assert response.status_code == 422
