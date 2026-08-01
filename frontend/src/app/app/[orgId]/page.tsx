"use client";

import { useParams } from "next/navigation";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ClipboardList, Clock, Eye, CheckCircle2, ArrowRight, Send, Users } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { Badge, Button, Card, PageHeader, Skeleton } from "@/components/ui";
import { GettingStarted } from "@/components/getting-started";

export default function DashboardPage() {
  const { orgId } = useParams<{ orgId: string }>();
  const { data: inspections, isLoading } = useQuery({
    queryKey: ["inspections", orgId],
    queryFn: () => endpoints.listInspections(orgId),
  });

  const list = inspections ?? [];
  const counts = list.reduce<Record<string, number>>((acc, i) => {
    acc[i.status] = (acc[i.status] ?? 0) + 1;
    return acc;
  }, {});

  const tiles = [
    { label: "Total inspections", value: list.length, icon: ClipboardList, color: "text-brand bg-brand/10" },
    { label: "In progress", value: counts["in_progress"] ?? 0, icon: Clock, color: "text-blue-600 bg-blue-50" },
    { label: "Awaiting review", value: counts["submitted"] ?? 0, icon: Eye, color: "text-amber-600 bg-amber-50" },
    { label: "Published", value: counts["published"] ?? 0, icon: CheckCircle2, color: "text-emerald-600 bg-emerald-50" },
  ];

  const recent = list.slice(0, 6);

  return (
    <div>
      <PageHeader
        title="Dashboard"
        subtitle="Overview of your inspection activity."
        actions={
          <div className="flex gap-2">
            <Link href={`/app/${orgId}/customers`}><Button variant="secondary"><Send className="h-4 w-4" /> Request info</Button></Link>
            <Link href={`/app/${orgId}/customers`}><Button><Users className="h-4 w-4" /> Customers</Button></Link>
          </div>
        }
      />

      <GettingStarted orgId={orgId} />

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {tiles.map((t) => {
          const Icon = t.icon;
          return (
            <Card key={t.label} className="flex items-center gap-4">
              <div className={`flex h-11 w-11 items-center justify-center rounded-xl ${t.color}`}>
                <Icon className="h-5 w-5" />
              </div>
              <div>
                {isLoading ? (
                  <Skeleton className="h-7 w-10" />
                ) : (
                  <div className="text-2xl font-semibold tracking-tight">{t.value}</div>
                )}
                <div className="text-xs text-gray-500">{t.label}</div>
              </div>
            </Card>
          );
        })}
      </div>

      <div className="mt-6">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="font-semibold">Recent inspections</h2>
          <Link href={`/app/${orgId}/inspections`} className="flex items-center gap-1 text-sm text-brand hover:underline">
            View all <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
        <Card className="divide-y divide-gray-100 p-0">
          {isLoading ? (
            <div className="space-y-3 p-5">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-10 w-full" />)}</div>
          ) : recent.length === 0 ? (
            <p className="p-6 text-sm text-gray-500">No inspections yet.</p>
          ) : (
            recent.map((i) => (
              <Link
                key={i.id}
                href={`/app/${orgId}/inspections/${i.id}`}
                className="flex items-center justify-between px-5 py-3.5 transition hover:bg-gray-50"
              >
                <div className="min-w-0">
                  <div className="font-medium text-gray-900">{i.reference}</div>
                  <div className="truncate text-sm text-gray-500">{i.customer_name} · {i.property_address}</div>
                </div>
                <Badge status={i.status}>{i.status.replace("_", " ")}</Badge>
              </Link>
            ))
          )}
        </Card>
      </div>
    </div>
  );
}
