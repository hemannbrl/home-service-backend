import { Camera, ClipboardCheck, FileCheck2, PenLine } from "lucide-react";

/** Branded split-screen layout for the auth screens (UX-8).
 *  Modeled on the CareerOS AuthLayout: a value panel over a dark indigo→slate
 *  gradient on the left (desktop) and the form floating in a card on the right.
 *  Every auth page renders its heading + form as `children`. */

const VALUE_PROPS = [
  {
    icon: ClipboardCheck,
    title: "Templates that fit your process",
    body: "Configurable, versioned inspection templates you reuse and refine over time.",
  },
  {
    icon: Camera,
    title: "Capture in the field",
    body: "Photos and findings on mobile, guided section by section as you walk the property.",
  },
  {
    icon: FileCheck2,
    title: "Branded, secure reports",
    body: "Generate polished PDF reports and share them through the customer portal.",
  },
  {
    icon: PenLine,
    title: "Quote, sign, get paid",
    body: "Send quotes, collect e-signatures, and take payments without leaving the report.",
  },
];

const SECTIONS = ["Templates", "Inspections", "Reports", "Quotes", "Payments", "Portal"];

export function AuthShell({ children }: { children: React.ReactNode }) {
  return (
    <main className="relative min-h-screen w-full overflow-hidden bg-gradient-to-br from-indigo-950 via-slate-950 to-slate-950 lg:grid lg:grid-cols-[1.05fr_1fr]">
      {/* decorative indigo glow across the whole page */}
      <div
        aria-hidden
        className="pointer-events-none absolute inset-0"
        style={{
          backgroundImage:
            "radial-gradient(40% 42% at 82% 4%, rgba(99,102,241,0.36), transparent 62%), radial-gradient(38% 40% at 4% 96%, rgba(129,140,248,0.16), transparent 60%)",
        }}
      />

      {/* Brand / value panel — desktop only */}
      <aside className="relative z-10 hidden flex-col justify-between px-10 py-12 text-white lg:flex xl:px-16">
        <div className="flex items-center gap-2.5">
          <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-white/10 font-bold ring-1 ring-white/20 backdrop-blur">
            HS
          </span>
          <span className="text-lg font-semibold tracking-tight">Inspection Platform</span>
        </div>

        <div className="max-w-md">
          <span className="inline-flex items-center rounded-full border border-white/15 bg-white/5 px-3 py-1 text-xs font-medium text-white/75">
            Multi-tenant inspection platform
          </span>
          <h2 className="mt-5 text-3xl font-bold leading-tight tracking-tight xl:text-4xl">
            Inspections, documented and delivered — beautifully.
          </h2>
          <p className="mt-3 text-sm/6 text-white/70">
            Run guided inspections, generate branded reports, and get paid — one workspace from the
            first template to the homeowner&rsquo;s signature.
          </p>

          <ul className="mt-9 space-y-5">
            {VALUE_PROPS.map(({ icon: Icon, title, body }) => (
              <li key={title} className="flex gap-3.5">
                <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-white/10 text-indigo-200 ring-1 ring-white/15">
                  <Icon className="h-[18px] w-[18px]" aria-hidden />
                </span>
                <div>
                  <p className="text-sm font-semibold">{title}</p>
                  <p className="mt-0.5 text-sm text-white/65">{body}</p>
                </div>
              </li>
            ))}
          </ul>
        </div>

        <div className="flex flex-wrap items-center gap-x-2.5 gap-y-1 text-xs text-white/50">
          {SECTIONS.map((s, i) => (
            <span key={s} className="flex items-center gap-2.5">
              {i > 0 && <span aria-hidden className="h-1 w-1 rounded-full bg-white/25" />}
              {s}
            </span>
          ))}
        </div>
      </aside>

      {/* Form panel — the gradient shows through; the form floats in a card */}
      <div className="relative z-10 flex min-h-screen items-center justify-center px-6 py-12">
        <div className="w-full max-w-sm animate-fade-in">
          {/* logo — mobile only (desktop shows it in the brand panel) */}
          <div className="mb-7 flex items-center gap-2.5 text-white lg:hidden">
            <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-white/10 font-bold ring-1 ring-white/20 backdrop-blur">
              HS
            </span>
            <span className="text-lg font-semibold tracking-tight">Inspection Platform</span>
          </div>

          <div className="rounded-2xl border border-gray-200 bg-white p-6 shadow-2xl sm:p-8">
            {children}
          </div>
        </div>
      </div>
    </main>
  );
}
