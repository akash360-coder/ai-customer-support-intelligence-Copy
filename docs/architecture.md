# Architecture

## Scope

This document describes the target architecture for the AI Customer Support & Ticket Intelligence System. It covers the foundation established in Stage 1 and boundaries reserved for later implementation stages.

## Goals

- Separate browser concerns from domain and infrastructure concerns.
- Keep ticket workflows independent from external AI providers.
- Make every AI decision traceable and subject to human approval.
- Support independent scaling of frontend and backend components.
- Allow PostgreSQL and retrieval technology choices to evolve behind service interfaces.
- Preserve security, auditability, maintainability, and testability.

## Major Components

### React Web Application

The frontend provides role-specific support experiences for customers and agents. It will communicate with the backend through versioned REST APIs.

Planned responsibilities:

- Ticket search and management views.
- Sentiment, category, priority, and routing information.
- AI response drafts and approval controls.
- Customer and support analytics.
- Authentication session handling.

The frontend will not contain business authorization rules or call AI providers directly.

### FastAPI REST API

FastAPI exposes versioned HTTP endpoints and owns request validation, authentication integration, response serialization, and HTTP error mapping.

API packages are separated from:

- Pydantic request and response schemas.
- SQLAlchemy persistence models.
- Domain and application services.
- External provider adapters.

Future routers may include tickets, users, teams, knowledge documents, analytics, and AI decisions.

### Authentication and Authorization

Authentication and authorization are reserved behind dedicated core or service boundaries.

Planned controls:

- Role-based access control for customers, agents, supervisors, and administrators.
- Ticket visibility rules.
- Protected approval actions.
- Server-side enforcement for every mutating operation.
- Short-lived access tokens and secure credential configuration.

Authorization decisions must not rely on frontend behavior.

### Business Services

Business services implement support workflows such as ticket creation, assignment, status changes, priority updates, routing, escalation, and response approval.

This layer will coordinate repositories and external services without depending directly on HTTP request objects.

### Database Layer

PostgreSQL is the system of record. SQLAlchemy will provide models and asynchronous database access. Alembic will manage schema migrations in future implementation stages.

The primary domain records are expected to include users, roles, teams, tickets, comments or conversations, ticket assignments, history events, knowledge documents, AI decisions, and approval records.

Repositories or sessions should keep SQL concerns out of business workflows. Sensitive fields should use appropriate database and application-level controls.

### AI Service Boundary

The AI boundary will expose provider-neutral operations such as classify, analyze sentiment, estimate urgency, draft response, and explain a recommendation.

Provider adapters should translate application requests into provider-specific calls and normalize provider responses into Pydantic models. API keys and provider settings must come from environment configuration.

AI outputs will be recommendations or drafts. Publishing a draft to a customer will require an explicit human approval workflow.

### Knowledge-Base and Retrieval Service

The knowledge service will own document ingestion, chunking, embedding generation, indexing, similarity retrieval, source attribution, and context assembly.

The initial vector-store preference is pgvector inside PostgreSQL because it reduces infrastructure complexity and keeps related operational data in one database. ChromaDB or a managed vector database may be reconsidered as data volume, isolation, scale, or managed operations require.

Retrieval results must retain source metadata so generated answers can be cited and audited.

## Component Communication

1. A user signs in through the frontend.
2. The frontend sends authenticated JSON requests to `/api/v1/...`.
3. API routers validate input with Pydantic and delegate to application services.
4. Services enforce workflow and authorization rules.
5. Repositories persist domain state in PostgreSQL through SQLAlchemy.
6. AI workflows call an AI adapter for classification or response generation.
7. The knowledge service retrieves evidence from the vector store and knowledge metadata.
8. AI results are persisted as traceable recommendation or decision records.
9. A support agent reviews the proposed result and explicitly approves or rejects it.
10. The approval workflow records the decision and publishes only approved content.

## Data Flow

```mermaid
sequenceDiagram
    actor Customer
    participant UI as React Frontend
    participant API as FastAPI
    participant Svc as Ticket Service
    participant DB as PostgreSQL
    participant AI as AI Adapter
    participant RAG as Retrieval Service

    Customer->>UI: Submit or view ticket
    UI->>API: REST request
    API->>Svc: Validated command or query
    Svc->>DB: Read or persist ticket state
    Svc->>AI: Analyze or generate proposal
    AI->>RAG: Retrieve relevant knowledge
    RAG->>DB: Retrieve sources and vectors
    RAG-->>AI: Relevant context
    AI-->>Svc: Structured recommendation
    Svc->>DB: Store AI decision and source metadata
    Svc-->>API: Ticket and recommendation
    API-->>UI: JSON response
```

## Configuration

Environment-specific values must be supplied through environment variables or a secure secret manager. `.env.example` documents variable names without real credentials.

Configuration will be centralized in Pydantic settings rather than distributed across modules. Provider-specific settings should remain behind provider abstractions.

## Security and Privacy

- Validate all request input.
- Enforce authorization in the backend.
- Never include secrets in source code or browser bundles.
- Use parameterized database access through SQLAlchemy.
- Apply HTTPS in deployed environments.
- Minimize and classify prompt and knowledge data.
- Use retention and deletion policies for customer and AI data.
- Log audit events without writing secrets or sensitive prompt content.
- Add rate limits and abuse controls before public deployment.

## Reliability and Error Handling

- Use structured application logs and correlation IDs.
- Return stable, sanitized API errors.
- Use provider timeouts and bounded retries.
- Classify provider failures separately from validation and authorization failures.
- Fall back to rule-based or human workflow behavior when AI services are unavailable.
- Keep writes transactional where a ticket update and audit record must remain consistent.

## Scalability

The modular monolith is the recommended starting shape: a FastAPI application with clearly separated domains and service boundaries, rather than premature microservices.

Later scaling options include:

- Stateless API deployments behind a load balancer.
- PostgreSQL read replicas for analytics if workload warrants it.
- Background workers for embeddings and expensive AI operations.
- Dedicated retrieval indexes or managed vector services as needed.
- OpenTelemetry metrics, traces, and logs for operational visibility.

## Deployment

Future deployment should use environment-specific configuration, container images, database migrations, HTTPS, secure secret management, CI checks, and least-privilege database roles.

## Stage 2 Database Schema

| Table | Purpose |
| --- | --- |
| `tickets` | Customer support tickets and assigned team |
| `users` | Future authentication and authorization identities |
| `support_teams` | Groups that can receive ticket assignments |
| `audit_logs` | Ticket creation, update, status, assignment, and deletion history |

Important relationships:

- `tickets.assigned_team_id` references `support_teams.id` and uses `ON DELETE SET NULL`.
- `audit_logs.actor_id` references `users.id` and uses `ON DELETE SET NULL`.
- `audit_logs.ticket_id` is retained without a foreign key so deletion history survives ticket deletion.
- Ticket status and priority are indexed for filtering.
- Ticket creation date and audit timestamps are indexed.

The test suite uses isolated in-memory SQLite databases. PostgreSQL remains the runtime database; PostgreSQL migration SQL uses PostgreSQL UUID values.

## Stage 2 API and Error Behavior

FastAPI routes are separated into versioned ticket and team routers. Pydantic schemas validate request bodies and serialize responses. Services own ticket assignment and audit behavior; HTTP handlers do not contain database workflows.

Not-found records return `404`, conflicts return `409`, validation failures return `422`, and successful deletion returns `204`. Health checks return `503` when the database SELECT fails.

## Stage 2 Limitations

- No authentication or role-based authorization is implemented.
- No password field or plaintext password storage is added.
- No public API exposure is recommended.
- No AI, RAG, vector database, or automatic routing behavior is implemented.

## Stage 3 Authentication Architecture

The authentication flow uses a bearer JWT:

1. A user registers or is created by an administrator.
2. The password is validated and hashed with Argon2.
3. Login verifies the Argon2 hash and active account status.
4. FastAPI creates a signed, short-lived JWT containing user ID and role.
5. Protected dependencies verify the signature and expiration.
6. The current user is loaded from PostgreSQL and rechecked for active status.
7. Role and team/assignment checks enforce authorization in backend services.

JWT configuration is read from `JWT_SECRET_KEY`, `JWT_ALGORITHM`, and `ACCESS_TOKEN_EXPIRE_MINUTES`.

Roles:

- `ADMIN`: full operational and user management access.
- `TEAM_LEAD`: access to team tickets and assignment of users within the team.
- `SUPPORT_AGENT`: access to tickets assigned to the agent.
- `CUSTOMER`: ticket access based on matching customer email.

Audit records include actor identity for ticket and user operations. Security events such as registration and login use the same audit table with `entity_type=user`. Ticket audit records remain queryable after ticket deletion because `ticket_id` is retained and ticket deletion does not remove the audit rows.

Deployment requires HTTPS, a cryptographically random JWT secret, secure secret storage, and a production identity/provider decision before public exposure.

## Stage 4 Frontend Integration

The React application is a separate browser client. It communicates only with the versioned FastAPI endpoints over Axios.

- Axios attaches `Authorization: Bearer <token>` from sessionStorage.
- TanStack Query caches tickets, teams, users, and audit history.
- Protected routes require `/auth/me` to return an active user.
- Frontend navigation and controls mirror backend roles but do not enforce security.
- CORS is explicit and credentialed, with origins supplied by `CORS_ORIGINS`.
- Dashboard metrics are calculated from actual paginated ticket responses and are limited to permitted API data.
- Ticket comments and customer-agent conversations are not implemented because the backend has no comment API.

## Stage 5 AI Ticket Intelligence

AI analysis uses a provider abstraction behind `AIAnalysisProvider`. The OpenAI implementation reads `OPENAI_API_KEY`, `OPENAI_MODEL`, and `OPENAI_TIMEOUT_SECONDS` from settings and creates structured Pydantic output.

The flow is:

1. A permitted support user requests analysis for a ticket.
2. The ticket service rechecks authentication and existing ticket visibility rules.
3. The AI service creates a PENDING database record and audit request event.
4. The provider analyzes only ticket subject, description, customer name, and existing category hint.
5. Provider JSON is validated against Pydantic enums and key-information structures.
6. Successful output is stored with provider/model/status metadata.
7. Failed output is persisted as FAILED with a safe error message.
8. The frontend displays latest/history records but does not mutate priority, status, or send a reply.

AI records use `ticket_analyses` with a ticket foreign key and cascade deletion with the ticket. Multiple analyses are retained per ticket.

Provider credentials are server-only. Missing credentials and provider failures return explicit 503-style analysis errors while the ticket system remains usable.
