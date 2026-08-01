import { describe, expect, it } from "vitest";
import { AxiosError } from "axios";
import { toApiError } from "./api";

describe("toApiError", () => {
  it("extracts detail and status from an axios error", () => {
    const err = new AxiosError("Request failed");
    // @ts-expect-error minimal response shape for the test
    err.response = { status: 403, data: { detail: "Nope." } };
    const result = toApiError(err);
    expect(result.status).toBe(403);
    expect(result.detail).toBe("Nope.");
  });

  it("collects field errors from a DRF-style body", () => {
    const err = new AxiosError("Bad request");
    // @ts-expect-error minimal response shape for the test
    err.response = { status: 400, data: { email: ["already exists"] } };
    const result = toApiError(err);
    expect(result.fieldErrors?.email).toEqual(["already exists"]);
  });

  it("falls back for non-axios errors", () => {
    expect(toApiError(new Error("boom")).detail).toBe("Something went wrong.");
  });
});
