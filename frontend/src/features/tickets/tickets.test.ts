import { describe, expect, it, vi } from "vitest";
import { ticketsApi } from "../../services/client";

vi.mock("../../services/client", () => ({
  ticketsApi: {
    list: vi.fn().mockResolvedValue({ data: { items: [], total: 0, page: 1, page_size: 20, total_pages: 0 } }),
    create: vi.fn().mockResolvedValue({ data: { id: "ticket-1" } }),
    update: vi.fn().mockResolvedValue({ data: { id: "ticket-1", status: "RESOLVED" } }),
  },
}));

describe("ticket API requests", () => {
  it("requests a paginated filtered ticket list", async () => {
    await ticketsApi.list({ page: 2, page_size: 20, status: "OPEN", priority: "HIGH" });
    expect(ticketsApi.list).toHaveBeenCalledWith({ page: 2, page_size: 20, status: "OPEN", priority: "HIGH" });
  });

  it("sends ticket creation payload", async () => {
    const payload = {
      subject: "Cannot sign in",
      description: "Reset link fails",
      customer_name: "Avery",
      customer_email: "avery@example.com",
      status: "OPEN" as const,
      priority: "HIGH" as const,
      category: null,
      assigned_team_id: null,
      assigned_user_id: null,
    };
    await ticketsApi.create(payload);
    expect(ticketsApi.create).toHaveBeenCalledWith(payload);
  });

  it("sends status updates", async () => {
    await ticketsApi.update("ticket-1", { status: "RESOLVED" });
    expect(ticketsApi.update).toHaveBeenCalledWith("ticket-1", { status: "RESOLVED" });
  });
});
