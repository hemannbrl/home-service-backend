import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { Badge, Button } from "./ui";

describe("ui primitives", () => {
  it("renders a primary button by default", () => {
    render(<Button>Save</Button>);
    const btn = screen.getByRole("button", { name: "Save" });
    expect(btn).toBeInTheDocument();
    expect(btn.className).toContain("bg-brand");
  });

  it("applies the danger variant", () => {
    render(<Button variant="danger">Delete</Button>);
    expect(screen.getByRole("button", { name: "Delete" }).className).toContain("bg-red-600");
  });

  it("renders a severity badge with the matching tone", () => {
    render(<Badge tone="critical">critical</Badge>);
    expect(screen.getByText("critical").className).toContain("bg-red-50");
  });

  it("maps a status to a tone", () => {
    render(<Badge status="published">published</Badge>);
    expect(screen.getByText("published").className).toContain("emerald");
  });
});
