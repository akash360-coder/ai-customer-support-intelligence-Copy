import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { describe, expect, it } from "vitest";
import { AuthProvider } from "../../app/AuthContext";
import { ProtectedRoute } from "../../app/ProtectedRoute";
import { LoginPage } from "./LoginPage";
import { RegisterPage } from "./RegisterPage";

function renderWithProviders(ui: React.ReactNode) {
  const queryClient = new QueryClient();
  return render(
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <MemoryRouter initialEntries={["/login"]}>{ui}</MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>,
  );
}

describe("authentication forms", () => {
  it("validates required login fields", async () => {
    renderWithProviders(<Routes><Route path="/login" element={<LoginPage />} /></Routes>);
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Email is required");
  });

  it("validates registration password confirmation", async () => {
    renderWithProviders(<Routes><Route path="/login" element={<RegisterPage />} /></Routes>);
    await userEvent.type(screen.getByLabelText("Full name"), "Test Customer");
    await userEvent.type(screen.getByLabelText("Email"), "test@example.com");
    await userEvent.type(screen.getByLabelText("Password"), "StrongPassword1!");
    await userEvent.type(screen.getByLabelText("Confirm password"), "DifferentPassword1!");
    await userEvent.click(screen.getByRole("button", { name: "Create account" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Passwords do not match");
  });

  it("redirects protected routes to login", async () => {
    sessionStorage.clear();
    render(
      <AuthProvider>
        <MemoryRouter initialEntries={["/dashboard"]}>
          <Routes>
            <Route element={<ProtectedRoute />}>
              <Route path="/dashboard" element={<div>Dashboard</div>} />
            </Route>
            <Route path="/login" element={<div>Login screen</div>} />
          </Routes>
        </MemoryRouter>
      </AuthProvider>,
    );
    expect(await screen.findByText("Login screen")).toBeInTheDocument();
  });
});
