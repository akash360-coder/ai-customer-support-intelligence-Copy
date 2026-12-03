import { api } from "./api";
import type {
  AuditEntry,
  TicketAnalysis,
  PaginatedTickets,
  Team,
  Ticket,
  TicketPriority,
  TicketStatus,
  User,
  UserRole,
} from "../types";

export const authApi = {
  register: (payload: { full_name: string; email: string; password: string }) =>
    api.post<User>("/auth/register", payload),
  login: (payload: { email: string; password: string }) =>
    api.post<{ access_token: string; token_type: string }>("/auth/login", payload),
  me: () => api.get<User>("/auth/me"),
};

export const ticketsApi = {
  list: (params: {
    page: number;
    page_size: number;
    status?: TicketStatus;
    priority?: TicketPriority;
    assigned_team_id?: string;
  }) => api.get<PaginatedTickets>("/tickets", { params }),
  get: (id: string) => api.get<Ticket>(`/tickets/${id}`),
  create: (payload: {
    subject: string;
    description: string;
    customer_name: string;
    customer_email: string;
    status: TicketStatus;
    priority: TicketPriority;
    category: string | null;
    assigned_team_id: string | null;
    assigned_user_id: string | null;
  }) => api.post<Ticket>("/tickets", payload),
  update: (id: string, payload: Partial<Ticket>) =>
    api.patch<Ticket>(`/tickets/${id}`, payload),
  delete: (id: string) => api.delete(`/tickets/${id}`),
  history: (id: string) => api.get<AuditEntry[]>(`/tickets/${id}/history`),
  analyze: (id: string) =>
    api.post<TicketAnalysis>(`/tickets/${id}/ai-analysis`),
  latestAnalysis: (id: string) =>
    api.get<TicketAnalysis | null>(`/tickets/${id}/ai-analysis/latest`),
  analysisHistory: (id: string) =>
    api.get<TicketAnalysis[]>(`/tickets/${id}/ai-analysis/history`),
};

export const teamsApi = {
  list: () => api.get<Team[]>("/teams"),
  create: (payload: { name: string; description: string | null }) =>
    api.post<Team>("/teams", payload),
};

export const usersApi = {
  list: () => api.get<User[]>("/users"),
  get: (id: string) => api.get<User>(`/users/${id}`),
  create: (payload: {
    full_name: string;
    email: string;
    password: string;
    role: UserRole;
    support_team_id: string | null;
    is_active: boolean;
  }) => api.post<User>("/users", payload),
  update: (id: string, payload: Partial<User>) =>
    api.patch<User>(`/users/${id}`, payload),
};
