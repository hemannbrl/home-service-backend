import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AskReport } from "./AskReport";
import { endpoints } from "@/lib/endpoints";

vi.mock("@/lib/endpoints", () => ({
  endpoints: { publicReportAsk: vi.fn() },
}));

function renderWithClient(ui: React.ReactNode) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(<QueryClientProvider client={qc}>{ui}</QueryClientProvider>);
}

describe("AskReport (homeowner Q&A widget)", () => {
  it("disables Ask until a question is entered, then shows the grounded answer", async () => {
    (endpoints.publicReportAsk as ReturnType<typeof vi.fn>).mockResolvedValue({
      answer: "The roof issue is minor and not urgent.",
    });
    const user = userEvent.setup();
    renderWithClient(<AskReport token="tok123" />);

    const ask = screen.getByRole("button", { name: "Ask" });
    expect(ask).toBeDisabled();

    await user.type(screen.getByPlaceholderText(/how serious is the roof issue/i), "Is my roof okay?");
    expect(ask).toBeEnabled();

    await user.click(ask);
    expect(endpoints.publicReportAsk).toHaveBeenCalledWith("tok123", "Is my roof okay?");
    await waitFor(() =>
      expect(screen.getByText("The roof issue is minor and not urgent.")).toBeInTheDocument(),
    );
  });
});
