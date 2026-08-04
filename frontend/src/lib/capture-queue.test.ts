import { beforeEach, describe, expect, it } from "vitest";
import {
  enqueueCapture,
  isOnline,
  listCaptures,
  newCaptureKey,
  removeCapture,
  subscribe,
} from "./capture-queue";

beforeEach(() => localStorage.clear());

describe("capture-queue (offline field capture)", () => {
  it("enqueues and lists captures per inspection, oldest first", () => {
    enqueueCapture({ key: "a", orgId: "o", inspectionId: "i1", note: "first", createdAt: 1 });
    enqueueCapture({ key: "b", orgId: "o", inspectionId: "i1", note: "second", createdAt: 2 });
    enqueueCapture({ key: "c", orgId: "o", inspectionId: "i2", note: "other", createdAt: 3 });
    expect(listCaptures("i1").map((c) => c.key)).toEqual(["a", "b"]);
    expect(listCaptures("i2").map((c) => c.note)).toEqual(["other"]);
  });

  it("is idempotent — the same key never duplicates (safe to retry)", () => {
    enqueueCapture({ key: "a", orgId: "o", inspectionId: "i", note: "x", createdAt: 1 });
    enqueueCapture({ key: "a", orgId: "o", inspectionId: "i", note: "x", createdAt: 1 });
    expect(listCaptures("i")).toHaveLength(1);
  });

  it("removes a capture by key", () => {
    enqueueCapture({ key: "a", orgId: "o", inspectionId: "i", note: "x", createdAt: 1 });
    removeCapture("a");
    expect(listCaptures("i")).toHaveLength(0);
  });

  it("notifies subscribers on change", () => {
    let calls = 0;
    const unsub = subscribe(() => { calls += 1; });
    enqueueCapture({ key: "a", orgId: "o", inspectionId: "i", note: "x", createdAt: 1 });
    removeCapture("a");
    unsub();
    enqueueCapture({ key: "b", orgId: "o", inspectionId: "i", note: "y", createdAt: 2 });
    expect(calls).toBe(2); // enqueue + remove, not after unsubscribe
  });

  it("generates unique keys", () => {
    expect(newCaptureKey()).not.toBe(newCaptureKey());
  });

  it("reports a boolean online status", () => {
    expect(typeof isOnline()).toBe("boolean");
  });

  it("survives corrupt storage", () => {
    localStorage.setItem("hsi_capture_queue", "not json");
    expect(listCaptures("i")).toEqual([]);
  });
});
