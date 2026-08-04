// Offline-first field capture queue.
//
// Inspectors work where there's no signal. A note captured offline is stored
// locally and synced when connectivity returns; each entry carries a stable
// `key` used as the server-side idempotency key, so a retry never duplicates.

export type QueuedCapture = {
  key: string;
  orgId: string;
  inspectionId: string;
  note: string;
  createdAt: number;
};

const STORAGE_KEY = "hsi_capture_queue";
type Listener = () => void;
const listeners = new Set<Listener>();

function read(): QueuedCapture[] {
  if (typeof localStorage === "undefined") return [];
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
  } catch {
    return [];
  }
}

function write(items: QueuedCapture[]) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(items));
  listeners.forEach((l) => l());
}

export function newCaptureKey(): string {
  return typeof crypto !== "undefined" && "randomUUID" in crypto
    ? crypto.randomUUID()
    : `cap-${Date.now()}-${Math.floor(Math.random() * 1e9)}`;
}

export function enqueueCapture(entry: QueuedCapture): void {
  const q = read();
  if (!q.some((c) => c.key === entry.key)) {
    q.push(entry);
    write(q);
  }
}

export function listCaptures(inspectionId: string): QueuedCapture[] {
  return read()
    .filter((c) => c.inspectionId === inspectionId)
    .sort((a, b) => a.createdAt - b.createdAt);
}

export function removeCapture(key: string): void {
  write(read().filter((c) => c.key !== key));
}

export function subscribe(listener: Listener): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

export function isOnline(): boolean {
  return typeof navigator === "undefined" ? true : navigator.onLine;
}
