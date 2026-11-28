import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { LoaderCircle, Plus } from "lucide-react";
import { teamsApi } from "../../services/client";
import { getApiError } from "../../services/api";
import { Card, LoadingBlock, PageHeader } from "../../components/ui";

export function TeamsPage() {
  const queryClient = useQueryClient();
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState("");
  const teams = useQuery({ queryKey: ["teams"], queryFn: () => teamsApi.list().then((response) => response.data) });
  const createMutation = useMutation({
    mutationFn: () => teamsApi.create({ name, description: description || null }),
    onSuccess: () => { void queryClient.invalidateQueries({ queryKey: ["teams"] }); setOpen(false); setName(""); setDescription(""); },
    onError: (caught) => setError(getApiError(caught, "Unable to create team.")),
  });
  const submit = (event: FormEvent) => {
    event.preventDefault();
    setError("");
    if (name.trim().length < 2) return setError("Team name must contain at least 2 characters.");
    createMutation.mutate();
  };
  return (
    <>
      <PageHeader title="Support teams" description="Organize support staff and ticket routing." action={<button onClick={() => setOpen(true)} className="flex items-center gap-2 rounded-lg bg-slate-950 px-4 py-2.5 text-sm font-semibold text-white"><Plus size={17} /> Add team</button>} />
      {teams.isLoading ? <LoadingBlock /> : teams.isError ? <Card className="p-6 text-sm text-red-700">Unable to load teams.</Card> : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {teams.data?.map((team) => (
            <Card key={team.id} className="p-5">
              <div className="flex items-start justify-between"><h2 className="font-semibold">{team.name}</h2><span className={`rounded-md px-2 py-1 text-xs font-semibold ${team.is_active ? "bg-emerald-50 text-emerald-700" : "bg-slate-100 text-slate-600"}`}>{team.is_active ? "Active" : "Inactive"}</span></div>
              <p className="mt-3 min-h-10 text-sm text-slate-500">{team.description ?? "No description."}</p>
              <p className="mt-4 text-xs text-slate-400">Created {new Date(team.created_at).toLocaleDateString()}</p>
            </Card>
          ))}
        </div>
      )}
      {open && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/30 p-5">
          <form onSubmit={submit} className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl">
            <h2 className="text-lg font-semibold">Create team</h2>
            {error && <div className="mt-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div>}
            <label className="mt-5 block text-sm font-medium">Team name<input value={name} onChange={(event) => setName(event.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm" /></label>
            <label className="mt-4 block text-sm font-medium">Description<textarea rows={4} value={description} onChange={(event) => setDescription(event.target.value)} className="mt-2 w-full rounded-lg border border-slate-300 px-3 py-2.5 text-sm" /></label>
            <div className="mt-6 flex justify-end gap-3"><button type="button" onClick={() => setOpen(false)} className="rounded-lg border border-slate-300 px-4 py-2.5 text-sm">Cancel</button><button disabled={createMutation.isPending} className="flex items-center gap-2 rounded-lg bg-slate-950 px-4 py-2.5 text-sm font-semibold text-white">{createMutation.isPending && <LoaderCircle className="animate-spin" size={16} />}Create team</button></div>
          </form>
        </div>
      )}
    </>
  );
}
