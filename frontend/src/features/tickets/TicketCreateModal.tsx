import { useState, type FormEvent } from "react";
import { LoaderCircle, X } from "lucide-react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { teamsApi, ticketsApi, usersApi } from "../../services/client";
import { getApiError } from "../../services/api";
import type { TicketPriority, TicketStatus, UserRole } from "../../types";

export function TicketCreateModal({ role, onClose }: { role: UserRole; onClose: () => void }) {
  const queryClient = useQueryClient();
  const [error, setError] = useState("");
  const [form, setForm] = useState({
    subject: "",
    description: "",
    customer_name: "",
    customer_email: "",
    status: "OPEN" as TicketStatus,
    priority: "MEDIUM" as TicketPriority,
    category: "",
    assigned_team_id: "",
    assigned_user_id: "",
  });
  const teams = useQuery({ queryKey: ["teams"], queryFn: () => teamsApi.list().then((res) => res.data), enabled: role !== "SUPPORT_AGENT" });
  const users = useQuery({ queryKey: ["users"], queryFn: () => usersApi.list().then((res) => res.data), enabled: role === "ADMIN" });
  const mutation = useMutation({
    mutationFn: () => ticketsApi.create({
      ...form,
      category: form.category || null,
      assigned_team_id: form.assigned_team_id || null,
      assigned_user_id: form.assigned_user_id || null,
    }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["tickets"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard-tickets"] });
      onClose();
    },
    onError: (caught) => setError(getApiError(caught, "Unable to create ticket.")),
  });
  const submit = (event: FormEvent) => {
    event.preventDefault();
    setError("");
    if (form.subject.trim().length < 3 || form.description.trim().length < 3) {
      setError("Subject and description must contain at least 3 characters.");
      return;
    }
    mutation.mutate();
  };
  const update = (field: keyof typeof form, value: string) =>
    setForm((current) => ({ ...current, [field]: value }));

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-slate-950/30 p-0 sm:items-center sm:p-5">
      <form onSubmit={submit} className="max-h-[92vh] w-full max-w-2xl overflow-y-auto rounded-t-2xl bg-white p-6 shadow-xl sm:rounded-2xl">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold">Create ticket</h2>
          <button type="button" onClick={onClose} className="rounded-md p-2 text-slate-500 hover:bg-slate-100" aria-label="Close"><X size={18} /></button>
        </div>
        {error && <div className="mt-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700" role="alert">{error}</div>}
        <div className="mt-5 grid gap-4 sm:grid-cols-2">
          <label className="sm:col-span-2 text-sm font-medium text-slate-700">Subject
            <input value={form.subject} onChange={(event) => update("subject", event.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm" />
          </label>
          <label className="text-sm font-medium text-slate-700">Customer name
            <input value={form.customer_name} onChange={(event) => update("customer_name", event.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm" />
          </label>
          <label className="text-sm font-medium text-slate-700">Customer email
            <input type="email" value={form.customer_email} onChange={(event) => update("customer_email", event.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm" />
          </label>
          <label className="sm:col-span-2 text-sm font-medium text-slate-700">Description
            <textarea rows={5} value={form.description} onChange={(event) => update("description", event.target.value)} className="mt-2 w-full resize-y rounded-lg border border-slate-300 px-3 py-2.5 text-sm" />
          </label>
          <label className="text-sm font-medium text-slate-700">Status
            <select value={form.status} onChange={(event) => update("status", event.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm">
              {["OPEN", "IN_PROGRESS", "WAITING_FOR_CUSTOMER", "RESOLVED", "CLOSED"].map((value) => <option key={value}>{value}</option>)}
            </select>
          </label>
          <label className="text-sm font-medium text-slate-700">Priority
            <select value={form.priority} onChange={(event) => update("priority", event.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm">
              {["LOW", "MEDIUM", "HIGH", "URGENT"].map((value) => <option key={value}>{value}</option>)}
            </select>
          </label>
          <label className="text-sm font-medium text-slate-700">Category
            <input value={form.category} onChange={(event) => update("category", event.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm" />
          </label>
          {role !== "SUPPORT_AGENT" && (
            <label className="text-sm font-medium text-slate-700">Support team
              <select value={form.assigned_team_id} onChange={(event) => update("assigned_team_id", event.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm">
                <option value="">Unassigned</option>
                {teams.data?.filter((team) => team.is_active).map((team) => <option key={team.id} value={team.id}>{team.name}</option>)}
              </select>
            </label>
          )}
          {role === "ADMIN" && (
            <label className="text-sm font-medium text-slate-700">Assigned user
              <select value={form.assigned_user_id} onChange={(event) => update("assigned_user_id", event.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm">
                <option value="">Unassigned</option>
                {users.data?.filter((user) => user.is_active).map((user) => <option key={user.id} value={user.id}>{user.full_name}</option>)}
              </select>
            </label>
          )}
        </div>
        <div className="mt-6 flex justify-end gap-3">
          <button type="button" onClick={onClose} className="rounded-lg border border-slate-300 px-4 py-2.5 text-sm font-medium">Cancel</button>
          <button disabled={mutation.isPending} className="flex items-center gap-2 rounded-lg bg-slate-950 px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-60">
            {mutation.isPending && <LoaderCircle className="animate-spin" size={16} />} Create ticket
          </button>
        </div>
      </form>
    </div>
  );
}
