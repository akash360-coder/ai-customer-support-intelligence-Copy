import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, LoaderCircle, Trash2 } from "lucide-react";
import { useAuth } from "../../app/AuthContext";
import { teamsApi, ticketsApi, usersApi } from "../../services/client";
import { getApiError } from "../../services/api";
import { Card, LoadingBlock, PriorityBadge, StatusBadge } from "../../components/ui";
import type { TicketStatus } from "../../types";

export function TicketDetailsPage() {
  const { ticketId } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { user } = useAuth();
  const [error, setError] = useState("");
  const [analysisError, setAnalysisError] = useState("");
  const ticket = useQuery({
    queryKey: ["ticket", ticketId],
    queryFn: () => ticketsApi.get(ticketId!).then((response) => response.data),
    enabled: Boolean(ticketId),
  });
  const history = useQuery({
    queryKey: ["ticket-history", ticketId],
    queryFn: () => ticketsApi.history(ticketId!).then((response) => response.data),
    enabled: Boolean(ticketId),
  });
  const latestAnalysis = useQuery({
    queryKey: ["ticket-ai-latest", ticketId],
    queryFn: () => ticketsApi.latestAnalysis(ticketId!).then((response) => response.data),
    enabled: Boolean(ticketId),
  });
  const analysisHistory = useQuery({
    queryKey: ["ticket-ai-history", ticketId],
    queryFn: () => ticketsApi.analysisHistory(ticketId!).then((response) => response.data),
    enabled: Boolean(ticketId),
  });
  const analyzeMutation = useMutation({
    mutationFn: () => ticketsApi.analyze(ticketId!),
    onSuccess: () => {
      setAnalysisError("");
      void queryClient.invalidateQueries({ queryKey: ["ticket-ai-latest", ticketId] });
      void queryClient.invalidateQueries({ queryKey: ["ticket-ai-history", ticketId] });
    },
    onError: (caught) => setAnalysisError(getApiError(caught, "Unable to analyze this ticket.")),
  });
  const teams = useQuery({ queryKey: ["teams"], queryFn: () => teamsApi.list().then((response) => response.data) });
  const users = useQuery({ queryKey: ["users"], queryFn: () => usersApi.list().then((response) => response.data), enabled: user?.role === "ADMIN" });
  const updateMutation = useMutation({
    mutationFn: (payload: Record<string, unknown>) => ticketsApi.update(ticketId!, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["ticket", ticketId] });
      void queryClient.invalidateQueries({ queryKey: ["ticket-history", ticketId] });
      void queryClient.invalidateQueries({ queryKey: ["tickets"] });
    },
    onError: (caught) => setError(getApiError(caught, "Unable to update ticket.")),
  });
  const deleteMutation = useMutation({
    mutationFn: () => ticketsApi.delete(ticketId!),
    onSuccess: () => navigate("/tickets"),
    onError: (caught) => setError(getApiError(caught, "Unable to delete ticket.")),
  });

  if (ticket.isLoading) return <LoadingBlock label="Loading ticket" />;
  if (ticket.isError) return <Card className="p-6 text-sm text-red-700">Unable to load this ticket or it is outside your permitted view.</Card>;
  const data = ticket.data!;
  const canUpdate = user?.role === "ADMIN" || user?.role === "TEAM_LEAD" || user?.role === "SUPPORT_AGENT";

  const updateStatus = (event: FormEvent) => {
    event.preventDefault();
    setError("");
    const status = (event.currentTarget as HTMLFormElement).status.value as TicketStatus;
    updateMutation.mutate({ status });
  };

  return (
    <>
      <button onClick={() => navigate("/tickets")} className="mb-5 flex items-center gap-2 text-sm font-medium text-slate-600"><ArrowLeft size={16} /> Back to tickets</button>
      {error && <div className="mb-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700" role="alert">{error}</div>}
      <div className="grid gap-5 xl:grid-cols-[1fr_340px]">
        <Card className="p-6">
          <div className="flex flex-col gap-4 border-b border-slate-200 pb-5 sm:flex-row sm:items-start sm:justify-between">
            <div><p className="text-xs font-medium text-slate-500">Ticket #{data.id.slice(0, 8).toUpperCase()}</p><h1 className="mt-2 text-2xl font-semibold text-slate-950">{data.subject}</h1></div>
            <div className="flex gap-2"><StatusBadge value={data.status} /><PriorityBadge value={data.priority} /></div>
          </div>
          <div className="mt-6">
            <h2 className="text-sm font-semibold">Description</h2>
            <p className="mt-3 whitespace-pre-wrap text-sm leading-6 text-slate-600">{data.description}</p>
          </div>
          <div className="mt-8 grid gap-4 border-t border-slate-200 pt-6 sm:grid-cols-2">
            <div><p className="text-xs text-slate-500">Customer</p><p className="mt-1 text-sm font-medium">{data.customer_name}</p><p className="mt-1 text-sm text-slate-500">{data.customer_email}</p></div>
            <div><p className="text-xs text-slate-500">Category</p><p className="mt-1 text-sm font-medium">{data.category ?? "Uncategorized"}</p></div>
            <div><p className="text-xs text-slate-500">Created</p><p className="mt-1 text-sm font-medium">{new Date(data.created_at).toLocaleString()}</p></div>
            <div><p className="text-xs text-slate-500">Last updated</p><p className="mt-1 text-sm font-medium">{new Date(data.updated_at).toLocaleString()}</p></div>
          </div>
        </Card>
        <div className="space-y-5">
          <Card className="p-5">
            <h2 className="text-sm font-semibold">Assignment</h2>
            <dl className="mt-4 space-y-4 text-sm">
              <div className="flex justify-between gap-3"><dt className="text-slate-500">Team</dt><dd className="text-right font-medium">{teams.data?.find((team) => team.id === data.assigned_team_id)?.name ?? "Unassigned"}</dd></div>
              <div className="flex justify-between gap-3"><dt className="text-slate-500">Assigned user</dt><dd className="text-right font-medium">{users.data?.find((item) => item.id === data.assigned_user_id)?.full_name ?? "Unassigned"}</dd></div>
            </dl>
          </Card>
          {canUpdate && (
            <Card className="p-5">
              <h2 className="text-sm font-semibold">Update status</h2>
              <form onSubmit={updateStatus} className="mt-4">
                <select name="status" defaultValue={data.status} className="w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm">
                  {["OPEN","IN_PROGRESS","WAITING_FOR_CUSTOMER","RESOLVED","CLOSED"].map((status) => <option key={status}>{status}</option>)}
                </select>
                <button disabled={updateMutation.isPending} className="mt-3 flex w-full items-center justify-center gap-2 rounded-lg bg-slate-950 px-4 py-2.5 text-sm font-semibold text-white">
                  {updateMutation.isPending && <LoaderCircle className="animate-spin" size={16} />} Update status
                </button>
              </form>
              {user?.role === "ADMIN" && (
                <button onClick={() => { if (window.confirm("Delete this ticket?")) deleteMutation.mutate(); }} className="mt-3 flex w-full items-center justify-center gap-2 rounded-lg border border-red-200 px-4 py-2.5 text-sm font-semibold text-red-700">
                  <Trash2 size={16} /> Delete ticket
                </button>
              )}
            </Card>
          )}
          <Card className="p-5">
            <div className="flex items-start justify-between gap-3">
              <div>
                <h2 className="text-sm font-semibold">AI analysis</h2>
                <p className="mt-1 text-xs text-slate-500">Recommendations only; no automatic changes or replies.</p>
              </div>
              {user?.role !== "CUSTOMER" && (
                <button
                  onClick={() => analyzeMutation.mutate()}
                  disabled={analyzeMutation.isPending}
                  className="flex shrink-0 items-center gap-2 rounded-lg bg-slate-950 px-3 py-2 text-xs font-semibold text-white disabled:opacity-60"
                >
                  {analyzeMutation.isPending && <LoaderCircle className="animate-spin" size={14} />}
                  Analyze with AI
                </button>
              )}
            </div>
            {analysisError && (
              <div className="mt-4 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700" role="alert">
                {analysisError}
              </div>
            )}
            {latestAnalysis.isLoading ? (
              <div className="py-6 text-xs text-slate-500">Loading analysis...</div>
            ) : latestAnalysis.isError ? (
              <div className="py-6 text-xs text-red-700">Unable to load AI analysis.</div>
            ) : latestAnalysis.data ? (
              latestAnalysis.data.status === "COMPLETED" ? (
                <div className="mt-5 space-y-4">
                  <div className="grid grid-cols-3 gap-2">
                    <div className="rounded-lg bg-slate-50 p-3"><p className="text-[10px] uppercase text-slate-500">Category</p><p className="mt-1 text-xs font-semibold">{latestAnalysis.data.category}</p></div>
                    <div className="rounded-lg bg-slate-50 p-3"><p className="text-[10px] uppercase text-slate-500">Priority</p><p className="mt-1 text-xs font-semibold">{latestAnalysis.data.priority}</p></div>
                    <div className="rounded-lg bg-slate-50 p-3"><p className="text-[10px] uppercase text-slate-500">Sentiment</p><p className="mt-1 text-xs font-semibold">{latestAnalysis.data.sentiment}</p></div>
                  </div>
                  <div><p className="text-xs font-semibold">Summary</p><p className="mt-2 text-xs leading-5 text-slate-600">{latestAnalysis.data.summary}</p></div>
                  {latestAnalysis.data.key_information && (
                    <div>
                      <p className="text-xs font-semibold">Key information</p>
                      <p className="mt-2 text-xs text-slate-600"><span className="font-medium">Main issue:</span> {latestAnalysis.data.key_information.main_issue}</p>
                      {latestAnalysis.data.key_information.error_messages.length > 0 && (
                        <p className="mt-1 text-xs text-slate-600"><span className="font-medium">Errors:</span> {latestAnalysis.data.key_information.error_messages.join(", ")}</p>
                      )}
                      {latestAnalysis.data.key_information.product_references.length > 0 && (
                        <p className="mt-1 text-xs text-slate-600"><span className="font-medium">References:</span> {latestAnalysis.data.key_information.product_references.join(", ")}</p>
                      )}
                    </div>
                  )}
                  <div><p className="text-xs font-semibold">Suggested response</p><p className="mt-2 whitespace-pre-wrap rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs leading-5 text-slate-600">{latestAnalysis.data.suggested_response}</p></div>
                  {user?.role !== "CUSTOMER" && analysisHistory.data && analysisHistory.data.length > 1 && (
                    <p className="text-[11px] text-slate-400">{analysisHistory.data.length} analyses are preserved for this ticket.</p>
                  )}
                </div>
              ) : (
                <div className="mt-4 text-xs text-red-700">
                  {latestAnalysis.data.status === "FAILED"
                    ? latestAnalysis.data.error_message ?? "AI analysis failed."
                    : "AI analysis is pending."}
                </div>
              )
            ) : (
              <div className="py-6 text-xs text-slate-500">
                {user?.role === "CUSTOMER" ? "No AI analysis is available." : "No AI analysis has been generated."}
              </div>
            )}
          </Card>
          <Card className="p-5">
            <h2 className="text-sm font-semibold">Activity history</h2>
            {history.isLoading ? <div className="py-6 text-sm text-slate-500">Loading history...</div> : history.isError ? <div className="py-6 text-sm text-red-700">Unable to load history.</div> : history.data?.length ? (
              <div className="mt-4 space-y-4">
                {history.data.map((entry) => (
                  <div key={entry.id} className="border-l-2 border-slate-200 pl-3">
                    <p className="text-xs font-semibold text-slate-700">{entry.action.replaceAll("_", " ")}</p>
                    {entry.new_value && <p className="mt-1 text-xs text-slate-500">{entry.new_value}</p>}
                    <p className="mt-1 text-xs text-slate-400">{new Date(entry.created_at).toLocaleString()}</p>
                  </div>
                ))}
              </div>
            ) : <p className="mt-4 text-sm text-slate-500">No activity has been recorded.</p>}
          </Card>
        </div>
      </div>
    </>
  );
}
