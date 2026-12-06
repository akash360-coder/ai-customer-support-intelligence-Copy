# AI Customer Support & Ticket Intelligence System

## Project Overview

AI Customer Support & Ticket Intelligence System is a planned full-stack business application for managing customer support tickets with AI-assisted classification, sentiment analysis, prioritization, response suggestions, routing, and knowledge-base retrieval.

This repository contains the implemented project foundation through Stage 5. AI analysis is provider-backed and optional; the application remains usable when OpenAI credentials are missing.

## AI Analysis

Authorized users can request ticket analysis from the ticket details page. Results include category, suggested priority, sentiment, a factual summary, key information, and a draft suggested response.

The result is persisted as one record in an analysis history; it never changes the ticket's actual status or priority and never sends a response to the customer.

Configure a local OpenAI credential with:

```text
OPENAI_API_KEY=replace_with_openai_api_key
OPENAI_MODEL=gpt-4o-mini
OPENAI_TIMEOUT_SECONDS=30
```

Never commit `.env` or real API credentials. If `OPENAI_API_KEY` is absent, analysis endpoints return a clear service-unavailable error and the rest of the application remains available.

Stage 5 AI endpoints:

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/api/v1/tickets/{ticket_id}/ai-analysis` | Generate and persist one analysis |
| `GET` | `/api/v1/tickets/{ticket_id}/ai-analysis/latest` | Retrieve the latest analysis |
| `GET` | `/api/v1/tickets/{ticket_id}/ai-analysis/history` | Retrieve preserved analysis history |

## Frontend Features

The React frontend provides a role-aware support workspace with:

- Login and customer registration.
- Protected application routes.
- Dashboard metrics calculated from permitted backend ticket data.
- Ticket listing, search, status/priority filters, pagination, creation, details, status updates, and deletion for authorized roles.
- Ticket activity history.
- Administrator user management.
- Administrator support-team management.
- Loading, empty, validation, forbidden, network, and server error states.

The frontend does not replace backend authorization. It only hides unavailable actions and navigation.

## Frontend Architecture

Frontend source code is organized under feature modules:

- `src/app`: application routing, authentication context, and route guards.
- `src/components`: shared layout and reusable UI elements.
- `src/features/auth`: login and registration.
- `src/features/dashboard`: role-aware operational overview.
- `src/features/tickets`: ticket table, creation, details, and history.
- `src/features/users`: administrator user management.
- `src/features/teams`: administrator team management.
- `src/services`: Axios API client and typed API operations.
- `src/types`: shared TypeScript models.

TanStack Query handles server data caching and invalidation. sessionStorage holds the current access token because this Stage uses the backend access token directly in the browser. This storage is not protected from XSS and must be replaced or supplemented with a hardened token strategy before public deployment. No token is written to localStorage or logged.

## Implemented Backend Features

- Asynchronous FastAPI application under `/api/v1`.
- PostgreSQL models for tickets, users, support teams, and audit logs.
- Ticket creation, retrieval, listing, update, and deletion.
- Ticket status and priority validation.
- Team assignment validation and team detail, create, update, and safe deletion operations.
- Paginated ticket listing with full-dataset search, status, priority, and team filters.
- Administrator user search, filters, and pagination; the unfiltered `GET /users` response remains a list for existing clients.
- Creation, update, assignment, status, and deletion audit entries.
- Ticket history endpoint.
- Database health reporting.
- Alembic migrations.

Authentication and role-based authorization are implemented for local use. JWT secrets must be configured and the API must run behind HTTPS before deployment. This API must not be publicly exposed as a production service until transport security and production hardening are complete.

## Business Problem

Support teams often manage large ticket volumes across disconnected tools. Manual classification and routing can delay responses, inconsistent priorities can affect service levels, and agents spend significant time searching for approved answers.

The system is intended to help organizations:

- Centralize ticket information and history.
- Surface likely sentiment, category, urgency, and priority.
- Suggest evidence-based responses for human review.
- Route tickets to appropriate teams.
- Provide support leaders with operational analytics.
- Keep AI actions auditable and under human control.

## Proposed Solution

The system will use a modular React frontend and FastAPI backend with PostgreSQL as the primary persistent data store. Domain services will isolate ticket workflows from infrastructure, while a dedicated AI service boundary will allow model providers and retrieval implementations to evolve independently.

AI-generated outputs will be stored as proposals or recommendations, not automatically sent to customers. Future implementations will require human approval before a response is published.

## Planned Features

- Customer ticket creation and management.
- Automatic ticket categorization.
- Customer sentiment analysis.
- Urgency and priority detection.
- AI-generated response suggestions.
- Knowledge-base question answering using RAG.
- Intelligent ticket routing.
- Customer support analytics dashboard.
- Human approval before sending AI-generated responses.
- Ticket history and AI decision tracking.
- Role-based authentication and authorization.

These items describe the future roadmap; they are not claims of implemented functionality.

## Technology Stack

| Area | Technology |
| --- | --- |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy |
| Frontend | React, TypeScript, Tailwind CSS |
| Database | PostgreSQL |
| AI integration | Configurable LLM provider, embeddings, RAG |
| Retrieval | pgvector initially, subject to benchmarking |
| Development | Git, GitHub, VS Code, GitHub Copilot |

Provider SDK dependencies are intentionally not added until a future implementation stage.

## High-Level Architecture

```mermaid
flowchart LR
    U[Customer or Support Agent] --> W[React Web Application]
    W -->|REST / JSON| A[FastAPI Backend]

    A --> AUTH[Authentication and Authorization]
    A --> API[API Routers]
    API --> SVC[Business Services]
    SVC --> REPO[Repositories / SQLAlchemy]
    REPO --> DB[(PostgreSQL)]

    SVC --> AI[AI Service Boundary]
    AI --> LLM[Configurable LLM Provider]
    SVC --> KB[Knowledge / Retrieval Service]
    KB --> VS[(Vector Store)]
    KB --> DB
```

The frontend communicates only through versioned REST endpoints. The backend keeps HTTP concerns in API routers, domain workflows in services, persistence in repositories, and external AI providers behind replaceable interfaces.

Detailed component and data-flow documentation is available in [docs/architecture.md](docs/architecture.md).

## Project Folder Structure

```text
.
|-- backend/
|   |-- app/
|   |   |-- api/             # Versioned HTTP routers and schemas
|   |   |-- core/            # Settings and cross-cutting configuration
|   |   |-- db/              # SQLAlchemy engine, sessions, and migrations
|   |   |-- models/          # Persistent database models
|   |   |-- schemas/         # Pydantic API models
|   |   |-- services/        # Ticket and support business workflows
|   |   |-- ai/              # Future LLM and analysis integration boundary
|   |   `-- knowledge/       # Future embeddings and retrieval boundary
|   `-- pyproject.toml
|-- frontend/
|   |-- src/
|   |   |-- app/
|   |   |-- components/
|   |   |-- features/
|   |   `-- services/
|   `-- package.json
|-- docs/
|   `-- architecture.md
|-- .env.example
`-- README.md
```

## Local Development Setup

Prerequisites:

- Python 3.11 or newer
- Node.js 20 LTS or newer
- npm 10 or newer
- PostgreSQL 16 or newer
- Git

### 1. Clone and enter the repository

```bash
git clone <repository-url>
cd <repository-directory>
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

Replace every `replace_with_...` value before running environment-dependent services. Never commit `.env`.

### 3. Backend dependencies

Dependency manifest:

```bash
cd backend
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
```

### 4. Frontend dependencies

```bash
cd frontend
npm install
npm run dev
```

Copy `frontend/.env.example` to `frontend/.env` when overriding the default API URL:

```text
VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1
```

The frontend defaults to port `5173`. The backend accepts `CORS_ORIGINS` from environment configuration:

```text
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

Run frontend validation:

```bash
cd frontend
npm test
npm run lint
npm run build
```

### 5. Database

Provision PostgreSQL and set `DATABASE_URL` in the root `.env`. Backend settings load the root `.env` and then `backend/.env` (if present), regardless of whether commands run from the project root or `backend/`; values in `backend/.env` take precedence when both files exist. The Alembic migrations are included in this repository. The `create_admin` script can create the first administrator after applying them.

Create a local database and apply migrations:

```bash
cd backend
$env:DATABASE_URL="postgresql+asyncpg://<user>:<password>@localhost:5432/ticket_intelligence"
.venv\Scripts\alembic.exe upgrade head
```

Start the backend:

```bash
cd backend
.venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000
```

Open the interactive API documentation at `http://127.0.0.1:8000/docs`.

Run migrations, downgrade to no migration, or show migration history with:

```bash
.venv\Scripts\alembic.exe upgrade head
.venv\Scripts\alembic.exe downgrade base
.venv\Scripts\alembic.exe history
```

Run backend tests:

```bash
cd backend
.venv\Scripts\pytest.exe -q
```

## Implemented API Endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Report application and database connectivity health |
| `POST` | `/api/v1/tickets` | Create a ticket |
| `GET` | `/api/v1/tickets` | List paginated tickets with optional filters |
| `GET` | `/api/v1/tickets/{ticket_id}` | Retrieve a ticket |
| `PATCH` | `/api/v1/tickets/{ticket_id}` | Update ticket fields |
| `DELETE` | `/api/v1/tickets/{ticket_id}` | Delete a ticket |
| `GET` | `/api/v1/tickets/{ticket_id}/history` | Retrieve ticket audit history |
| `GET` | `/api/v1/teams` | List support teams |
| `POST` | `/api/v1/teams` | Create a support team |
| `GET` | `/api/v1/teams/{team_id}` | Retrieve a support team |
| `PATCH` | `/api/v1/teams/{team_id}` | Update team name, description, or active status (administrators) |
| `DELETE` | `/api/v1/teams/{team_id}` | Delete an unreferenced team; teams with ticket or user relationships must be deactivated instead (administrators) |
| `POST` | `/api/v1/auth/register` | Register a customer account |
| `POST` | `/api/v1/auth/login` | Login and receive a JWT |
| `GET` | `/api/v1/auth/me` | Return the current user |
| `POST` | `/api/v1/auth/change-password` | Change the current user's password |
| `POST` | `/api/v1/users` | Administrator creates a user |
| `GET` | `/api/v1/users` | Administrator lists users |

`GET /api/v1/tickets` accepts `search`, `status`, `priority`, `assigned_team_id`, `page`, and `page_size`. Search matches subject, description, customer name, and customer email across the caller's permitted ticket set before pagination. Ticket results retain the `{items, total, page, page_size, total_pages}` shape.

Administrators can filter `GET /api/v1/users` with `search`, `role`, and `is_active`, and request `page`/`page_size` pagination. Supplying any query parameter returns the same pagination shape as ticket listing; omitting all query parameters preserves the legacy plain-list response.
| `GET` | `/api/v1/users/{user_id}` | Administrator retrieves a user |
| `PATCH` | `/api/v1/users/{user_id}` | Administrator updates a user |

Example ticket creation request:

```json
{
  "subject": "Cannot sign in",
  "description": "The password reset link returns an error.",
  "customer_name": "Avery Customer",
  "customer_email": "avery@example.com",
  "status": "OPEN",
  "priority": "HIGH",
  "category": "account"
}
```

Example paginated response:

```json
{
  "items": [],
  "total": 0,
  "page": 1,
  "page_size": 20,
  "total_pages": 0
}
```

## Authentication

Set the following environment variables before starting the backend:

```text
JWT_SECRET_KEY=<at-least-32-random-characters>
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

Passwords are hashed with Argon2 and never stored or returned as plaintext. Passwords require at least 12 characters, including uppercase, lowercase, digit, and special characters.

Public registration creates only `CUSTOMER` accounts. Create the first administrator from the backend directory:

```bash
.venv\Scripts\python.exe -m app.scripts.create_admin
```

The command prompts securely for the administrator name, email, and password.

Authentication request examples:

```http
POST /api/v1/auth/register
Content-Type: application/json

{
  "full_name": "Example Customer",
  "email": "customer@example.com",
  "password": "CustomerPass1!"
}
```

```http
POST /api/v1/auth/login
Content-Type: application/json

{
  "email": "admin@example.com",
  "password": "StrongPassword1!"
}
```

Login returns:

```json
{
  "access_token": "<jwt>",
  "token_type": "bearer"
}
```

Send the token as `Authorization: Bearer <jwt>`.

## Role-Based Permission Matrix

| Capability | ADMIN | TEAM_LEAD | SUPPORT_AGENT | CUSTOMER |
| --- | --- | --- | --- | --- |
| View all tickets | Yes | Team tickets only | Assigned tickets only | Own matching email tickets |
| Create tickets | Yes | Yes | Yes | Yes |
| Update tickets | Yes | Team tickets | Assigned tickets | No |
| Delete tickets | Yes | No | No | No |
| Manage support teams | Yes | No | No | No |
| Manage users | Yes | No | No | No |
| View audit history | Authorized view | Team-related tickets | Assigned tickets | Own tickets |

Authentication protects existing ticket and team operations. Unauthorized mutations receive `403`; missing or invalid JWTs receive `401`.

## Future Development Roadmap

1. Stage 2: Authentication, database models, migrations, and ticket CRUD API.
2. Stage 3: React ticket workspace and core support workflows.
3. Stage 4: AI categorization, sentiment, priority, and explainable decision records.
4. Stage 5: Knowledge-base ingestion, embeddings, retrieval, and RAG responses.
5. Stage 6: Human approval workflows, routing rules, analytics, and observability.
6. Stage 7: Automated tests, security hardening, containers, CI/CD, and deployment.

## Contribution and Quality Expectations

- Keep domain logic independent of HTTP and framework details.
- Validate external inputs at API boundaries.
- Store AI recommendations and audit metadata without bypassing approval controls.
- Add focused tests with each implemented behavior.
- Do not commit credentials, generated secrets, or local environment files.
