import { NavLink, Outlet } from "react-router-dom";
import {
  BarChart3,
  Headphones,
  LogOut,
  TicketCheck,
  Users,
  UsersRound,
} from "lucide-react";
import { useAuth } from "../app/AuthContext";

const navigation = [
  { to: "/dashboard", label: "Overview", icon: BarChart3, roles: null },
  { to: "/tickets", label: "Tickets", icon: TicketCheck, roles: null },
  { to: "/users", label: "Users", icon: Users, roles: ["ADMIN"] },
  { to: "/teams", label: "Teams", icon: UsersRound, roles: ["ADMIN"] },
] as const;

export function Layout() {
  const { user, logout } = useAuth();
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 border-r border-slate-200 bg-white lg:flex lg:flex-col">
        <div className="flex h-16 items-center gap-3 border-b border-slate-200 px-6">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-slate-950 text-white">
            <Headphones size={19} />
          </div>
          <div>
            <div className="text-sm font-semibold text-slate-950">SupportDesk</div>
            <div className="text-xs text-slate-500">Ticket Intelligence</div>
          </div>
        </div>
        <nav className="flex-1 space-y-1 p-4">
          {navigation.map((item) => {
            if (item.roles && !item.roles.includes(user?.role as never)) return null;
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition ${
                    isActive
                      ? "bg-slate-100 text-slate-950"
                      : "text-slate-600 hover:bg-slate-50 hover:text-slate-950"
                  }`
                }
              >
                <Icon size={18} />
                {item.label}
              </NavLink>
            );
          })}
        </nav>
        <div className="border-t border-slate-200 p-4">
          <div className="mb-3 rounded-lg bg-slate-50 p-3">
            <div className="truncate text-sm font-semibold">{user?.full_name}</div>
            <div className="mt-0.5 text-xs text-slate-500">{user?.role.replaceAll("_", " ")}</div>
          </div>
          <button
            onClick={logout}
            className="flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium text-slate-600 hover:bg-slate-50"
          >
            <LogOut size={17} />
            Sign out
          </button>
        </div>
      </aside>
      <main className="lg:pl-64">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-slate-200 bg-white/95 px-5 backdrop-blur lg:px-8">
          <div className="flex items-center gap-2 lg:hidden">
            <Headphones size={20} />
            <span className="font-semibold">SupportDesk</span>
          </div>
          <div className="ml-auto flex items-center gap-3">
            <span className="hidden text-sm text-slate-500 sm:inline">{user?.email}</span>
            <button
              onClick={logout}
              className="rounded-md border border-slate-200 p-2 text-slate-500 lg:hidden"
              aria-label="Sign out"
            >
              <LogOut size={17} />
            </button>
          </div>
        </header>
        <div className="mx-auto max-w-[1500px] p-5 lg:p-8">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
