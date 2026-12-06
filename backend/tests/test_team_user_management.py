import pytest


@pytest.mark.asyncio
async def test_team_read_update_duplicate_and_deactivation(client):
    created = await client.post(
        "/api/v1/teams",
        json={"name": "Customer Care", "description": "Original description"},
    )
    team_id = created.json()["id"]

    details = await client.get(f"/api/v1/teams/{team_id}")
    updated = await client.patch(
        f"/api/v1/teams/{team_id}",
        json={"name": "Customer Care East", "description": "Updated description"},
    )
    other_team = await client.post("/api/v1/teams", json={"name": "Customer Care West"})
    duplicate = await client.post(
        "/api/v1/teams",
        json={"name": "customer care east"},
    )
    duplicate_update = await client.patch(
        f"/api/v1/teams/{team_id}",
        json={"name": "customer care west"},
    )
    inactive = await client.patch(
        f"/api/v1/teams/{team_id}",
        json={"is_active": False},
    )

    assert details.status_code == 200
    assert updated.status_code == 200
    assert updated.json()["name"] == "Customer Care East"
    assert duplicate.status_code == 409
    assert duplicate_update.status_code == 409
    assert other_team.status_code == 201
    assert inactive.status_code == 200
    assert inactive.json()["is_active"] is False


@pytest.mark.asyncio
async def test_team_deactivation_and_deletion_protect_relationships(
    client,
):
    team = await client.post("/api/v1/teams", json={"name": "Protected Team"})
    team_id = team.json()["id"]
    created = await client.post(
        "/api/v1/tickets",
        json={**_ticket_payload(), "assigned_team_id": team_id},
    )

    deactivated = await client.patch(
        f"/api/v1/teams/{team_id}",
        json={"is_active": False},
    )
    deleted = await client.delete(f"/api/v1/teams/{team_id}")

    assert created.status_code == 201
    assert deactivated.status_code == 409
    assert deleted.status_code == 409
    assert (await client.get(f"/api/v1/teams/{team_id}")).status_code == 200

    resolved = await client.patch(
        f"/api/v1/tickets/{created.json()['id']}",
        json={"status": "RESOLVED"},
    )
    deactivated_after_resolution = await client.patch(
        f"/api/v1/teams/{team_id}",
        json={"is_active": False},
    )
    assert resolved.status_code == 200
    assert deactivated_after_resolution.status_code == 200


@pytest.mark.asyncio
async def test_team_delete_is_allowed_without_relationships(client):
    team = await client.post("/api/v1/teams", json={"name": "Unused Team"})

    deleted = await client.delete(f"/api/v1/teams/{team.json()['id']}")

    assert deleted.status_code == 204
    assert (await client.get(f"/api/v1/teams/{team.json()['id']}")).status_code == 404


@pytest.mark.asyncio
async def test_team_delete_protects_user_membership(client):
    team = await client.post("/api/v1/teams", json={"name": "Member Team"})
    member = await _create_user(
        client,
        "Team Member",
        "team-member@example.com",
        "SUPPORT_AGENT",
    )
    updated = await client.patch(
        f"/api/v1/users/{member['id']}",
        json={"support_team_id": team.json()["id"]},
    )

    deleted = await client.delete(f"/api/v1/teams/{team.json()['id']}")

    assert updated.status_code == 200
    assert deleted.status_code == 409


@pytest.mark.asyncio
async def test_team_administration_is_restricted_to_admins(client):
    team = await client.post("/api/v1/teams", json={"name": "Admin Only Team"})
    headers = await _customer_headers(client)

    updated = await client.patch(
        f"/api/v1/teams/{team.json()['id']}",
        headers=headers,
        json={"name": "Customer Changed Team"},
    )

    assert updated.status_code == 403


@pytest.mark.asyncio
async def test_user_listing_search_filters_and_pagination(client):
    await _create_user(client, "Search Alpha", "alpha-user@example.com", "SUPPORT_AGENT")
    await _create_user(
        client,
        "Search Beta",
        "beta-user@example.com",
        "SUPPORT_AGENT",
        is_active=False,
    )
    await _create_user(client, "Different User", "different@example.com", "CUSTOMER")

    filtered = await client.get(
        "/api/v1/users",
        params={
            "search": "search",
            "role": "SUPPORT_AGENT",
            "is_active": "true",
            "page": 1,
            "page_size": 1,
        },
    )
    email_search = await client.get(
        "/api/v1/users",
        params={"search": "beta-user@example.com"},
    )
    legacy_list = await client.get("/api/v1/users")

    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert filtered.json()["page_size"] == 1
    assert "password_hash" not in filtered.json()["items"][0]
    assert email_search.json()["total"] == 1
    assert isinstance(legacy_list.json(), list)


@pytest.mark.asyncio
async def test_user_role_change_validates_team_membership(client):
    customer = await _create_user(
        client,
        "Role Change Customer",
        "role-change@example.com",
        "CUSTOMER",
    )

    invalid_lead = await client.patch(
        f"/api/v1/users/{customer['id']}",
        json={"role": "TEAM_LEAD"},
    )
    role_with_team = await client.patch(
        f"/api/v1/users/{customer['id']}",
        json={"role": "CUSTOMER", "support_team_id": "00000000-0000-0000-0000-000000000000"},
    )

    assert invalid_lead.status_code == 422
    assert role_with_team.status_code == 422


async def _create_user(
    client,
    full_name,
    email,
    role,
    *,
    is_active=True,
):
    response = await client.post(
        "/api/v1/users",
        json={
            "full_name": full_name,
            "email": email,
            "password": "TestUserPassword1!",
            "role": role,
            "is_active": is_active,
        },
    )
    assert response.status_code == 201
    return response.json()


def _ticket_payload():
    return {
        "subject": "Protected team ticket",
        "description": "A ticket prevents this team from being deleted.",
        "customer_name": "Team Customer",
        "customer_email": "team-customer@example.com",
    }


async def _customer_headers(client):
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Unauthorized Customer",
            "email": "unauthorized-team@example.com",
            "password": "CustomerPassword1!",
        },
    )
    assert response.status_code == 201
    login = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "unauthorized-team@example.com",
            "password": "CustomerPassword1!",
        },
    )
    return {"Authorization": f"Bearer {login.json()['access_token']}"}
