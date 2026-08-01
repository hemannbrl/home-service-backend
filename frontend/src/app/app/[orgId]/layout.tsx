"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname, useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import {
  LayoutDashboard,
  ClipboardCheck,
  CalendarClock,
  Users,
  Home,
  FileStack,
  ReceiptText,
  BarChart3,
  Megaphone,
  Inbox,
  Settings,
  Menu,
  X,
  ChevronsUpDown,
} from "lucide-react";
import { clsx } from "@/components/clsx";
import { UserMenu } from "@/components/user-menu";
import { VerifyBanner } from "@/components/verify-banner";
import { endpoints } from "@/lib/endpoints";

const NAV = [
  { label: "Dashboard", path: "", icon: LayoutDashboard },
  { label: "Schedule", path: "/schedule", icon: CalendarClock },
  { label: "Inspections", path: "/inspections", icon: ClipboardCheck },
  { label: "Customers", path: "/customers", icon: Users },
  { label: "Properties", path: "/properties", icon: Home },
  { label: "Templates", path: "/templates", icon: FileStack },
  { label: "Quotes", path: "/quotes", icon: ReceiptText },
  { label: "Analytics", path: "/analytics", icon: BarChart3 },
  { label: "Marketing", path: "/marketing", icon: Megaphone },
  { label: "Activity", path: "/activity", icon: Inbox },
  { label: "Settings", path: "/settings", icon: Settings },
];

export default function OrgLayout({ children }: { children: React.ReactNode }) {
  const { orgId } = useParams<{ orgId: string }>();
  const pathname = usePathname();
  const base = `/app/${orgId}`;
  const [mobileOpen, setMobileOpen] = useState(false);

  const { data: orgs } = useQuery({ queryKey: ["organizations"], queryFn: endpoints.listOrganizations });
  const org = orgs?.find((o) => o.id === orgId);

  const nav = (
    <nav className="flex-1 space-y-1 px-3">
      {NAV.map((item) => {
        const href = base + item.path;
        const active = item.path === "" ? pathname === base : pathname.startsWith(href);
        const Icon = item.icon;
        return (
          <Link
            key={item.path}
            href={href}
            onClick={() => setMobileOpen(false)}
            className={clsx(
              "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition",
              active
                ? "bg-brand/10 text-brand"
                : "text-gray-600 hover:bg-gray-100 hover:text-gray-900",
            )}
          >
            <Icon className={clsx("h-[18px] w-[18px]", active ? "text-brand" : "text-gray-400")} />
            {item.label}
          </Link>
        );
      })}
    </nav>
  );

  const brand = (
    <Link href="/app" className="flex items-center gap-2.5 px-5 py-4">
      <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand text-sm font-bold text-white">
        HS
      </div>
      <div className="min-w-0">
        <div className="truncate text-sm font-semibold text-gray-900">{org?.name ?? "Organization"}</div>
        <div className="flex items-center gap-1 text-xs text-gray-400">
          Switch <ChevronsUpDown className="h-3 w-3" />
        </div>
      </div>
    </Link>
  );

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Desktop sidebar */}
      <aside className="fixed inset-y-0 left-0 hidden w-64 flex-col border-r border-gray-200 bg-white lg:flex">
        {brand}
        {nav}
        <div className="px-5 py-3 text-xs text-gray-400">Inspection Platform</div>
      </aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <div className="absolute inset-0 bg-gray-900/40" onClick={() => setMobileOpen(false)} />
          <aside className="absolute inset-y-0 left-0 flex w-64 animate-fade-in flex-col border-r border-gray-200 bg-white">
            <div className="flex items-center justify-between pr-3">
              {brand}
              <button onClick={() => setMobileOpen(false)} className="rounded-lg p-1.5 hover:bg-gray-100">
                <X className="h-5 w-5 text-gray-500" />
              </button>
            </div>
            {nav}
          </aside>
        </div>
      )}

      <div className="lg:pl-64">
        {/* Top bar */}
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-gray-200 bg-white/80 px-4 backdrop-blur sm:px-6">
          <button
            onClick={() => setMobileOpen(true)}
            className="rounded-lg p-2 text-gray-500 hover:bg-gray-100 lg:hidden"
            aria-label="Open menu"
          >
            <Menu className="h-5 w-5" />
          </button>
          <div className="flex-1" />
          <UserMenu />
        </header>

        <VerifyBanner />
        <main className="mx-auto max-w-6xl animate-fade-in px-4 py-6 sm:px-6 lg:px-8">{children}</main>
      </div>
    </div>
  );
}
