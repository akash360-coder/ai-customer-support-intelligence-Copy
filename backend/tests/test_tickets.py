import pytest

pytest_plugins = ["pytest_asyncio"]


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
async def test_audit_history_remains_after_ticket_deletion(client, ticket_payload):
    created = await client.post("/api/v1/tickets", json=ticket_payload)
    ticket_id = created.json()["id"]

    deleted = await client.delete(f"/api/v1/tickets/{ticket_id}")
    history = await client.get(f"/api/v1/tickets/{ticket_id}/history")

    assert deleted.status_code == 204
    assert history.status_code == 200
    assert "DELETED" in [entry["action"] for entry in history.json()]
