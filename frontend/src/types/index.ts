export type UserRole = "ADMIN" | "TEAM_LEAD" | "SUPPORT_AGENT" | "CUSTOMER";
export type TicketStatus =
  | "OPEN"
  | "IN_PROGRESS"
  | "WAITING_FOR_CUSTOMER"
  | "RESOLVED"
  | "CLOSED";
export type TicketPriority = "LOW" | "MEDIUM" | "HIGH" | "URGENT";

export interface User {
  id: string;
  full_name: string;
  email: string;
  role: UserRole;
  is_active: boolean;
  support_team_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface Team {
  id: string;
  name: string;
  description: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface Ticket {
  id: string;
  subject: string;
  description: string;
  customer_name: string;
  customer_email: string;
  status: TicketStatus;
  priority: TicketPriority;
  category: string | null;
  assigned_team_id: string | null;
  assigned_user_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface PaginatedTickets {
  items: Ticket[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface AuditEntry {
  id: string;
  ticket_id: string | null;
  entity_type: string;
  entity_id: string | null;
  actor_id: string | null;
  action: string;
  previous_value: string | null;
  new_value: string | null;
  created_at: string;
}

export interface ExtractedKeyInformation {
  main_issue: string;
  product_references: string[];
  important_dates: string[];
  error_messages: string[];
  other_details: string[];
}

export interface TicketAnalysis {
  id: string;
  ticket_id: string;
  category: string | null;
  priority: string | null;
  sentiment: string | null;
  summary: string | null;
  suggested_response: string | null;
  key_information: ExtractedKeyInformation | null;
  provider: string;
  model: string;
  status: "PENDING" | "COMPLETED" | "FAILED";
  error_message: string | null;
  created_at: string;
}
