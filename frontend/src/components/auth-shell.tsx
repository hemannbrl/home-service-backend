import { ShieldCheck, Camera, FileCheck2 } from "lucide-react";

/** Branded split layout for auth screens (UX-8). */
export function AuthShell({ children }: { children: React.ReactNode }) {
  return (
    <main className="grid min-h-screen lg:grid-cols-2">
      {/* Brand panel */}
      <div className="relative hidden flex-col justify-between bg-gradient-to-br from-brand-700 to-brand-500 p-12 text-white lg:flex">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-white/15 font-bold backdrop-blur">HS</div>
          <span className="font-semibold">Inspection Platform</span>
        </div>
        <div>
          <h2 className="text-3xl font-semibold leading-tight tracking-tight">
            Inspections, documented and delivered — beautifully.
          </h2>
          <ul className="mt-8 space-y-4 text-white/85">
            <li className="flex items-center gap-3"><FileCheck2 className="h-5 w-5" /> Configurable, versioned templates</li>
            <li className="flex items-center gap-3"><Camera className="h-5 w-5" /> Mobile-first field capture</li>
            <li className="flex items-center gap-3"><ShieldCheck className="h-5 w-5" /> Branded, secure customer reports</li>
          </ul>
        </div>
        <p className="text-sm text-white/60">© Home-Service Inspection Platform</p>
      </div>

      {/* Form panel */}
      <div className="flex items-center justify-center bg-gray-50 px-6 py-12">
        <div className="w-full max-w-sm animate-fade-in">{children}</div>
      </div>
    </main>
  );
}
