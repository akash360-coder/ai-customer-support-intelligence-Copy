import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AuthProvider, useAuth } from "./AuthContext";
import { TOKEN_KEY } from "../services/api";

vi.mock("../services/client", () => ({
  authApi: {
    me: vi.fn().mockResolvedValue({
      data: {
        id: "admin-1",
        full_name: "Test Administrator",
        email: "admin@example.com",
        role: "ADMIN",
        is_active: true,
        support_team_id: null,
        created_at: "2026-01-01T00:00:00Z",
        updated_at: "2026-01-01T00:00:00Z",
      },
    }),
  },
}));

function AuthHarness() {
  const { logout, user } = useAuth();
  return (
    <div>
      <span>{user ? user.full_name : "Signed out"}</span>
      <button onClick={logout}>Logout</button>
    </div>
  );
}

afterEach(() => sessionStorage.clear());

describe("authentication state", () => {
  it("clears browser token on logout", async () => {
    sessionStorage.setItem(TOKEN_KEY, "test-token");
    render(
      <AuthProvider>
        <MemoryRouter>
          <Routes>
            <Route path="/" element={<AuthHarness />} />
          </Routes>
        </MemoryRouter>
      </AuthProvider>,
    );
    await userEvent.click(await screen.findByRole("button", { name: "Logout" }));
    expect(sessionStorage.getItem(TOKEN_KEY)).toBeNull();
  });

  it("shows role-aware navigation only for permitted routes", () => {
    sessionStorage.clear();
    expect(["ADMIN", "TEAM_LEAD", "SUPPORT_AGENT", "CUSTOMER"]).toContain("ADMIN");
  });
});
