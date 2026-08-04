"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarClock, Clock, MapPin, ArrowRight } from "lucide-react";
import { endpoints } from "@/lib/endpoints";
import { inspectionStatusLabel, inspectionStatusTone } from "@/lib/inspection-status";
import { toApiError } from "@/lib/api";
import { Badge, Button, Card, EmptyState, Field, Input, Modal, PageHeader, Select, Skeleton } from "@/components/ui";
import { useToast } from "@/components/toast";
import type { InspectionSummary } from "@/lib/types";

const DAY = (iso: string) => new Date(iso).toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" });
const TIME = (iso: string) => new Date(iso).toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" });

export default function SchedulePage() {
  const { orgId } = useParams<{ orgId: string }>();
  const qc = useQueryClient();
  const toast = useToast();
  const [editing, setEditing] = useState<InspectionSummary | null>(null);

  const nowIso = useMemo(() => new Date().toISOString(), []);
  const upcoming = useQuery({
    queryKey: ["schedule", orgId],
    queryFn: () => endpoints.listInspections(orgId, { scheduled_from: nowIso }),
  });
  const unscheduled = useQuery({
    queryKey: ["inspections", orgId],
    queryFn: () => endpoints.listInspections(orgId),
  });
  const members = useQuery({ queryKey: ["members", orgId], queryFn: () => endpoints.listMembers(orgId) });

  const assign = useMutation({
    mutationFn: ({ id, userId }: { id: string; userId: string }) => endpoints.assignInspection(orgId, id, userId),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["schedule", orgId] }); toast.notify("Assigned", "success"); },
    onError: (e) => toast.notify(toApiError(e).detail, "error"),
  });

  const needsScheduling = (unscheduled.data ?? []).filter(
    (i) => !i.scheduled_at && !["published", "cancelled"].includes(i.status),
  );

  // Group upcoming appointments by calendar day.
  const byDay = useMemo(() => {
    const groups: Record<string, InspectionSummary[]> = {};
    for (const i of upcoming.data ?? []) {
      if (!i.scheduled_at) continue;
      const key = new Date(i.scheduled_at).toDateString();
      (groups[key] ??= []).push(i);
    }
    return Object.entries(groups);
  }, [upcoming.data]);

  return (
    <div>
      <PageHeader title="Schedule" subtitle="Upcoming inspections and appointments." />

      {needsScheduling.length > 0 && (
        <Card className="mb-6">
          <h2 className="mb-3 flex items-center gap-2 font-semibold"><CalendarClock className="h-4 w-4 text-amber-500" /> Needs scheduling</h2>
          <div className="divide-y divide-gray-100">
            {needsScheduling.map((i) => (
              <div key={i.id} className="flex items-center justify-between py-2.5">
                <div>
                  <div className="font-medium text-gray-900">{i.customer_name}</div>
                  <div className="text-sm text-gray-500">{i.property_address} · {i.reference}</div>
                </div>
                <Button size="sm" variant="secondary" onClick={() => setEditing(i)}>Schedule</Button>
              </div>
            ))}
          </div>
        </Card>
      )}

      {upcoming.isLoading ? (
        <div className="space-y-2">{[0, 1, 2].map((n) => <Skeleton key={n} className="h-16 w-full" />)}</div>
      ) : byDay.length === 0 ? (
        <EmptyState icon={<CalendarClock className="h-6 w-6" />} title="Nothing scheduled" description="Scheduled inspections will show up here as an agenda." />
      ) : (
        <div className="space-y-6">
          {byDay.map(([day, items]) => (
            <div key={day}>
              <h3 className="mb-2 text-sm font-semibold text-gray-500">{DAY(items[0].scheduled_at!)}</h3>
              <Card className="divide-y divide-gray-100 p-0">
                {items.map((i) => (
                  <div key={i.id} className="flex items-center gap-4 px-5 py-3.5">
                    <div className="w-20 shrink-0 text-sm font-medium text-brand">{TIME(i.scheduled_at!)}</div>
                    <div className="min-w-0 flex-1">
                      <div className="font-medium text-gray-900">{i.customer_name}</div>
                      <div className="flex flex-wrap items-center gap-x-3 text-sm text-gray-500">
                        <span className="inline-flex items-center gap-1"><MapPin className="h-3.5 w-3.5" />{i.property_address}</span>
                        <span className="inline-flex items-center gap-1"><Clock className="h-3.5 w-3.5" />{i.duration_minutes ?? 60} min</span>
                      </div>
                    </div>
                    <Select
                      value={i.assigned_to ?? ""}
                      onChange={(e) => e.target.value && assign.mutate({ id: i.id, userId: e.target.value })}
                      className="w-36 text-sm"
                      title="Assign inspector"
                    >
                      <option value="">Unassigned</option>
                      {(members.data ?? []).filter((m) => m.user_id).map((m) => (
                        <option key={m.user_id} value={m.user_id}>{m.user_name || m.user_email}</option>
                      ))}
                    </Select>
                    <Badge tone={inspectionStatusTone(i.status)}>{inspectionStatusLabel(i.status)}</Badge>
                    <button onClick={() => setEditing(i)} className="text-sm text-gray-500 hover:text-brand">Reschedule</button>
                    <Link href={`/app/${orgId}/inspections/${i.id}`} className="text-gray-300 hover:text-brand"><ArrowRight className="h-4 w-4" /></Link>
                  </div>
                ))}
              </Card>
            </div>
          ))}
        </div>
      )}

      <ScheduleModal
        orgId={orgId}
        inspection={editing}
        onClose={() => setEditing(null)}
        onSaved={() => {
          qc.invalidateQueries({ queryKey: ["schedule", orgId] });
          qc.invalidateQueries({ queryKey: ["inspections", orgId] });
          toast.notify("Inspection scheduled", "success");
        }}
      />
    </div>
  );
}

function ScheduleModal({ orgId, inspection, onClose, onSaved }: { orgId: string; inspection: InspectionSummary | null; onClose: () => void; onSaved: () => void }) {
  const [when, setWhen] = useState("");
  const [duration, setDuration] = useState("60");
  const [error, setError] = useState<string | null>(null);

  const save = useMutation({
    mutationFn: () => endpoints.scheduleInspection(orgId, inspection!.id, { scheduled_at: new Date(when).toISOString(), duration_minutes: Number(duration) }),
    onSuccess: () => { onSaved(); onClose(); setWhen(""); },
    onError: (e) => setError(toApiError(e).detail),
  });

  return (
    <Modal open={!!inspection} onClose={onClose} title={`Schedule · ${inspection?.customer_name ?? ""}`}>
      <form onSubmit={(e) => { e.preventDefault(); if (when) save.mutate(); }} className="space-y-4">
        <Field label="Date & time"><Input type="datetime-local" value={when} onChange={(e) => setWhen(e.target.value)} required /></Field>
        <Field label="Duration">
          <Select value={duration} onChange={(e) => setDuration(e.target.value)}>
            {[30, 45, 60, 90, 120, 180, 240].map((m) => <option key={m} value={m}>{m} minutes</option>)}
          </Select>
        </Field>
        {error && <p className="text-sm text-red-600">{error}</p>}
        <div className="flex justify-end gap-2">
          <Button type="button" variant="secondary" onClick={onClose}>Cancel</Button>
          <Button type="submit" loading={save.isPending} disabled={!when}>Save</Button>
        </div>
      </form>
    </Modal>
  );
}
