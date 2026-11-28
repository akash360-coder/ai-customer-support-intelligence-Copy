import { useQuery } from "@tanstack/react-query";
import { AlertCircle, CircleCheckBig, Clock3, Inbox, TicketCheck } from "lucide-react";
import { ticketsApi } from "../../services/client";
import { Card, LoadingBlock, PageHeader, PriorityBadge, StatusBadge } from "../../components/ui";

export function DashboardPage() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["dashboard-tickets"],
    queryFn: () => ticketsApi.list({ page: 1, page_size: 100 }).then((response) => response.data),
  });
  const tickets = data?.items ?? [];
  const metrics = [
    { label: "Total tickets", value: data?.total ?? 0, icon: Inbox, tone: "text-slate-700" },
    { label: "Open", value: tickets.filter((ticket) => ticket.status === "OPEN").length, icon: Clock3, tone: "text-blue-700" },
    { label: "In progress", value: tickets.filter((ticket) => ticket.status === "IN_PROGRESS").length, icon: TicketCheck, tone: "text-violet-700" },
    { label: "Resolved", value: tickets.filter((ticket) => ticket.status === "RESOLVED").length, icon: CircleCheckBig, tone: "text-emerald-700" },
    { label: "High priority", value: tickets.filter((ticket) => ["HIGH", "URGENT"].includes(ticket.priority)).length, icon: AlertCircle, tone: "text-orange-700" },
  ];

  return (
    <>
      <PageHeader title="Support overview" description="Live operational metrics from permitted tickets." />
      {isLoading ? <LoadingBlock /> : isError ? <Card className="p-6 text-sm text-red-700">Unable to load ticket metrics.</Card> : (
        <>
          <div className="grid grid-cols-2 gap-3 xl:grid-cols-5">
            {metrics.map((metric) => {
              const Icon = metric.icon;
              return (
                <Card key={metric.label} className="p-4">
                  <div className="flex items-center justify-between">
                    <Icon className={metric.tone} size={18} />
                    <span className="text-2xl font-semibold tracking-tight">{metric.value}</span>
                  </div>
                  <p className="mt-3 text-xs font-medium text-slate-500">{metric.label}</p>
                </Card>
              );
            })}
          </div>
          <Card className="mt-5 overflow-hidden">
            <div className="border-b border-slate-200 px-5 py-4">
              <h2 className="text-sm font-semibold">Recent tickets</h2>
            </div>
            {tickets.length === 0 ? (
              <div className="p-8 text-center text-sm text-slate-500">No tickets are available in your permitted view.</div>
            ) : (
              <div className="divide-y divide-slate-100">
                {tickets.slice(0, 8).map((ticket) => (
                  <a key={ticket.id} href={`/tickets/${ticket.id}`} className="grid gap-2 px-5 py-4 hover:bg-slate-50 sm:grid-cols-[1fr_130px_100px] sm:items-center">
                    <div className="min-w-0"><p className="truncate text-sm font-medium text-slate-950">{ticket.subject}</p><p className="mt-1 text-xs text-slate-500">{ticket.customer_name}</p></div>
                    <StatusBadge value={ticket.status} />
                    <PriorityBadge value={ticket.priority} />
                  </a>
                ))}
              </div>
            )}
          </Card>
        </>
      )}
    </>
  );
}
