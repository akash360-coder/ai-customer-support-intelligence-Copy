import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { LoaderCircle, Plus, X } from "lucide-react";
import { teamsApi, usersApi } from "../../services/client";
import { getApiError } from "../../services/api";
import { Card, LoadingBlock, PageHeader } from "../../components/ui";
import type { UserRole } from "../../types";

export function UsersPage() {
  const queryClient = useQueryClient();
  const [open, setOpen] = useState(false);
  const [error, setError] = useState("");
  const [form, setForm] = useState({ full_name: "", email: "", password: "", role: "SUPPORT_AGENT" as UserRole, support_team_id: "", is_active: true });
  const users = useQuery({ queryKey: ["users"], queryFn: () => usersApi.list().then((response) => response.data) });
  const teams = useQuery({ queryKey: ["teams"], queryFn: () => teamsApi.list().then((response) => response.data) });
  const createMutation = useMutation({
    mutationFn: () => usersApi.create({ ...form, support_team_id: form.support_team_id || null }),
    onSuccess: () => { void queryClient.invalidateQueries({ queryKey: ["users"] }); setOpen(false); setForm({ full_name: "", email: "", password: "", role: "SUPPORT_AGENT", support_team_id: "", is_active: true }); },
    onError: (caught) => setError(getApiError(caught, "Unable to create user.")),
  });
  const submit = (event: FormEvent) => {
    event.preventDefault();
    setError("");
    if (form.full_name.trim().length < 2) return setError("Full name is required.");
    if (form.password.length < 12) return setError("Password must contain at least 12 characters.");
    createMutation.mutate();
  };
  const update = (field: keyof typeof form, value: string | boolean) => setForm((current) => ({ ...current, [field]: value }));
  const toggleActive = async (id: string, isActive: boolean) => {
    await usersApi.update(id, { is_active: isActive });
    void queryClient.invalidateQueries({ queryKey: ["users"] });
  };

  return (
    <>
      <PageHeader title="Users" description="Manage support staff accounts and team placement." action={<button onClick={() => setOpen(true)} className="flex items-center gap-2 rounded-lg bg-slate-950 px-4 py-2.5 text-sm font-semibold text-white"><Plus size={17} /> Add user</button>} />
      <Card>
        {users.isLoading ? <LoadingBlock /> : users.isError ? <div className="p-8 text-center text-sm text-red-700">Unable to load users.</div> : (
          <div className="overflow-x-auto">
            <table className="w-full text-left">
              <thead><tr className="border-b border-slate-200 text-xs font-medium uppercase tracking-wide text-slate-500"><th className="px-5 py-3">User</th><th className="px-5 py-3">Role</th><th className="px-5 py-3">Team</th><th className="px-5 py-3">Status</th></tr></thead>
              <tbody className="divide-y divide-slate-100">
                {users.data?.map((user) => (
                  <tr key={user.id}>
                    <td className="px-5 py-4"><p className="text-sm font-semibold">{user.full_name}</p><p className="mt-1 text-xs text-slate-500">{user.email}</p></td>
                    <td className="px-5 py-4 text-sm">{user.role.replaceAll("_", " ")}</td>
                    <td className="px-5 py-4 text-sm text-slate-600">{teams.data?.find((team) => team.id === user.support_team_id)?.name ?? "None"}</td>
                    <td className="px-5 py-4"><button onClick={() => void toggleActive(user.id, !user.is_active)} className={`rounded-md px-2 py-1 text-xs font-semibold ${user.is_active ? "bg-emerald-50 text-emerald-700" : "bg-slate-100 text-slate-600"}`}>{user.is_active ? "Active" : "Inactive"}</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
      {open && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/30 p-5">
          <form onSubmit={submit} className="w-full max-w-lg rounded-2xl bg-white p-6 shadow-xl">
            <div className="flex items-center justify-between"><h2 className="text-lg font-semibold">Create user</h2><button type="button" onClick={() => setOpen(false)} className="p-2 text-slate-500"><X size={18} /></button></div>
            {error && <div className="mt-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>}
            <div className="mt-5 grid gap-4 sm:grid-cols-2">
              <label className="sm:col-span-2 text-sm font-medium">Full name<input value={form.full_name} onChange={(event) => update("full_name", event.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm" /></label>
              <label className="sm:col-span-2 text-sm font-medium">Email<input type="email" value={form.email} onChange={(event) => update("email", event.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm" /></label>
              <label className="sm:col-span-2 text-sm font-medium">Password<input type="password" value={form.password} onChange={(event) => update("password", event.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm" /></label>
              <label className="text-sm font-medium">Role<select value={form.role} onChange={(event) => update("role", event.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm"><option value="CUSTOMER">Customer</option><option value="SUPPORT_AGENT">Support agent</option><option value="TEAM_LEAD">Team lead</option><option value="ADMIN">Admin</option></select></label>
              <label className="text-sm font-medium">Support team<select value={form.support_team_id} onChange={(event) => update("support_team_id", event.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm"><option value="">None</option>{teams.data?.map((team) => <option key={team.id} value={team.id}>{team.name}</option>)}</select></label>
            </div>
            <div className="mt-6 flex justify-end gap-3"><button type="button" onClick={() => setOpen(false)} className="rounded-lg border border-slate-300 px-4 py-2.5 text-sm">Cancel</button><button disabled={createMutation.isPending} className="flex items-center gap-2 rounded-lg bg-slate-950 px-4 py-2.5 text-sm font-semibold text-white">{createMutation.isPending && <LoaderCircle className="animate-spin" size={16} />}Create user</button></div>
          </form>
        </div>
      )}
    </>
  );
}
