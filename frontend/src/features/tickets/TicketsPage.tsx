import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Plus, Search } from "lucide-react";
import { useAuth } from "../../app/AuthContext";
import { teamsApi, ticketsApi } from "../../services/client";
import { Card, LoadingBlock, PageHeader, PriorityBadge, StatusBadge } from "../../components/ui";
import { TicketCreateModal } from "./TicketCreateModal";
import type { TicketPriority, TicketStatus } from "../../types";

export function TicketsPage() {
  const { user } = useAuth();
  const [page, setPage] = useState(1);
  const [status, setStatus] = useState<TicketStatus | "">("");
  const [priority, setPriority] = useState<TicketPriority | "">("");
  const [teamId, setTeamId] = useState("");
  const [search, setSearch] = useState("");
  const [creating, setCreating] = useState(false);
  const teams = useQuery({ queryKey: ["teams"], queryFn: () => teamsApi.list().then((res) => res.data) });
  const tickets = useQuery({
    queryKey: ["tickets", page, status, priority, teamId],
    queryFn: () => ticketsApi.list({
      page,
      page_size: 20,
      status: status || undefined,
      priority: priority || undefined,
      assigned_team_id: teamId || undefined,
    }).then((res) => res.data),
  });
  const filtered = tickets.data?.items.filter((ticket) =>
    `${ticket.subject} ${ticket.customer_name} ${ticket.customer_email} ${ticket.category ?? ""}`
      .toLowerCase()
      .includes(search.trim().toLowerCase())
  ) ?? [];

  return (
    <>
      <PageHeader title="Tickets" description="Search, filter, and manage support work." action={
        <button onClick={() => setCreating(true)} className="flex items-center gap-2 rounded-lg bg-slate-950 px-4 py-2.5 text-sm font-semibold text-white"><Plus size={17} /> New ticket</button>
      } />
      <Card>
        <div className="grid gap-3 border-b border-slate-200 p-4 md:grid-cols-[1fr_160px_160px_180px]">
          <div className="relative"><Search className="absolute left-3 top-2.5 text-slate-400" size={17} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search tickets" className="w-full rounded-lg border border-slate-300 py-2.5 pl-9 pr-3 text-sm" /></div>
          <select value={status} onChange={(event) => { setStatus(event.target.value as TicketStatus | ""); setPage(1); }} className="rounded-lg border border-slate-300 px-3 text-sm"><option value="">All statuses</option>{["OPEN","IN_PROGRESS","WAITING_FOR_CUSTOMER","RESOLVED","CLOSED"].map((value) => <option key={value}>{value}</option>)}</select>
          <select value={priority} onChange={(event) => { setPriority(event.target.value as TicketPriority | ""); setPage(1); }} className="rounded-lg border border-slate-300 px-3 text-sm"><option value="">All priorities</option>{["LOW","MEDIUM","HIGH","URGENT"].map((value) => <option key={value}>{value}</option>)}</select>
          {user?.role === "ADMIN" ? (
            <select value={teamId} onChange={(event) => { setTeamId(event.target.value); setPage(1); }} className="rounded-lg border border-slate-300 px-3 text-sm"><option value="">All teams</option>{teams.data?.map((team) => <option key={team.id} value={team.id}>{team.name}</option>)}</select>
          ) : <div />}
        </div>
        {tickets.isLoading ? <LoadingBlock label="Loading tickets" /> : tickets.isError ? <div className="p-8 text-center text-sm text-red-700">Unable to load tickets.</div> : filtered.length === 0 ? <div className="p-10 text-center text-sm text-slate-500">No tickets match the current view.</div> : (
          <div className="overflow-x-auto">
            <table className="w-full text-left">
              <thead><tr className="border-b border-slate-200 text-xs font-medium uppercase tracking-wide text-slate-500"><th className="px-5 py-3">Ticket</th><th className="px-5 py-3">Customer</th><th className="px-5 py-3">Status</th><th className="px-5 py-3">Priority</th><th className="px-5 py-3">Created</th></tr></thead>
              <tbody className="divide-y divide-slate-100">
                {filtered.map((ticket) => (
                  <tr key={ticket.id} className="hover:bg-slate-50">
                    <td className="max-w-sm px-5 py-4"><Link to={`/tickets/${ticket.id}`} className="block truncate text-sm font-semibold text-slate-950 hover:text-blue-700">{ticket.subject}</Link>{ticket.category && <span className="mt-1 block text-xs text-slate-500">{ticket.category}</span>}</td>
                    <td className="px-5 py-4 text-sm text-slate-600">{ticket.customer_name}</td>
                    <td className="px-5 py-4"><StatusBadge value={ticket.status} /></td>
                    <td className="px-5 py-4"><PriorityBadge value={ticket.priority} /></td>
                    <td className="px-5 py-4 text-sm text-slate-500">{new Date(ticket.created_at).toLocaleDateString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {tickets.data && tickets.data.total_pages > 1 && (
          <div className="flex items-center justify-between border-t border-slate-200 px-5 py-4">
            <span className="text-sm text-slate-500">Page {tickets.data.page} of {tickets.data.total_pages}</span>
            <div className="flex gap-2"><button disabled={page === 1} onClick={() => setPage((value) => value - 1)} className="rounded-md border border-slate-300 px-3 py-1.5 text-sm disabled:opacity-40">Previous</button><button disabled={page >= tickets.data.total_pages} onClick={() => setPage((value) => value + 1)} className="rounded-md border border-slate-300 px-3 py-1.5 text-sm disabled:opacity-40">Next</button></div>
          </div>
        )}
      </Card>
      {creating && user && <TicketCreateModal role={user.role} onClose={() => setCreating(false)} />}
    </>
  );
}
