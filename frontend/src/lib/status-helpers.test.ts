import { describe, expect, it } from "vitest";
import { inspectionStatusLabel, inspectionStatusTone } from "./inspection-status";
import { quoteStatusLabel } from "./quote-status";

describe("inspection status (3-state view)", () => {
  it("collapses internal states into three labels", () => {
    for (const s of ["draft", "scheduled", "in_progress", "submitted", "under_review", "approved"]) {
      expect(inspectionStatusLabel(s)).toBe("In progress");
    }
    expect(inspectionStatusLabel("published")).toBe("Sent to client");
    expect(inspectionStatusLabel("cancelled")).toBe("Cancelled");
  });

  it("maps to tones", () => {
    expect(inspectionStatusTone("in_progress")).toBe("blue");
    expect(inspectionStatusTone("published")).toBe("green");
    expect(inspectionStatusTone("cancelled")).toBe("gray");
  });
});

describe("quoteStatusLabel", () => {
  it("labels known statuses; approved reads as Sent", () => {
    expect(quoteStatusLabel("draft")).toBe("Draft");
    expect(quoteStatusLabel("sent")).toBe("Sent");
    expect(quoteStatusLabel("approved")).toBe("Sent");
    expect(quoteStatusLabel("declined")).toBe("Declined");
  });

  it("falls back to the raw status for unknowns", () => {
    expect(quoteStatusLabel("expired")).toBe("expired");
  });
});
