"use client";

import { usePathname, useRouter } from "next/navigation";
import Link from "next/link";
import { useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { Home, FileText, ReceiptText, Compass, LogOut, Settings } from "lucide-react";
import { useAuth } from "@/lib/auth";
import { endpoints } from "@/lib/endpoints";
import { isReportUnread } from "@/lib/portal-unread";
import { clsx } from "@/components/clsx";
import { Spinner } from "@/components/ui";
import { VerifyBanner } from "@/components/verify-banner";

const NAV = [
  { label: "Overview", path: "/portal", icon: Home },
  { label: "Reports", path: "/portal/reports", icon: FileText },
  { label: "Quotes", path: "/portal/quotes", icon: ReceiptText },
  { label: "Explore", path: "/portal/explore", icon: Compass },
];

const PUBLIC = ["/portal/login", "/portal/register", "/portal/magic"];

export default function PortalLayout({ children }: { children: React.ReactNode }) {
  const { user, loading, logout } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  const isPublic = PUBLIC.includes(pathname);

  useEffect(() => {
    if (!loading && !user && !isPublic) router.replace("/portal/login");
  }, [loading, user, isPublic, router]);

  const { data: reports } = useQuery({
    queryKey: ["portal-reports"],
    queryFn: () => endpoints.portalReports(),
    enabled: !!user && !isPublic,
    refetchInterval: 30000,
  });
  const unreadCount = (reports ?? []).filter((r) => isReportUnread(r.id, r.last_reply_at)).length;

  if (isPublic) return <>{children}</>;

  if (loading || !user)
    return <main className="flex min-h-screen items-center justify-center"><Spinner className="h-6 w-6" /></main>;

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="sticky top-0 z-20 border-b border-gray-200 bg-white">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-5 py-3">
          <Link href="/portal" className="flex items-center gap-2 font-semibold">
            <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-brand text-sm text-white">HS</span>
            My Home
          </Link>
          <nav className="hidden gap-1 sm:flex">
            {NAV.map((item) => {
              const active = item.path === "/portal" ? pathname === item.path : pathname.startsWith(item.path);
              const Icon = item.icon;
              return (
                <Link
                  key={item.path}
                  href={item.path}
                  className={clsx(
                    "flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium transition",
                    active ? "bg-brand/10 text-brand" : "text-gray-600 hover:bg-gray-100",
                  )}
                >
                  <Icon className="h-4 w-4" /> {item.label}
                  {item.path === "/portal/reports" && unreadCount > 0 && (
                    <span className="ml-0.5 rounded-full bg-brand px-1.5 text-xs font-semibold text-white">{unreadCount}</span>
                  )}
                </Link>
              );
            })}
          </nav>
          <div className="flex items-center gap-1">
            <Link
              href="/account"
              className="flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm text-gray-500 transition hover:bg-gray-100 hover:text-gray-800"
              title="Account settings"
            >
              <Settings className="h-4 w-4" /> <span className="hidden sm:inline">Account</span>
            </Link>
            <button
              onClick={async () => { await logout(); router.replace("/portal/login"); }}
              className="flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm text-gray-500 transition hover:bg-gray-100 hover:text-gray-800"
            >
              <LogOut className="h-4 w-4" /> <span className="hidden sm:inline">Sign out</span>
            </button>
          </div>
        </div>
        {/* mobile nav */}
        <nav className="flex gap-1 overflow-x-auto border-t border-gray-100 px-3 py-2 sm:hidden">
          {NAV.map((item) => {
            const active = item.path === "/portal" ? pathname === item.path : pathname.startsWith(item.path);
            return (
              <Link key={item.path} href={item.path} className={clsx("whitespace-nowrap rounded-lg px-3 py-1.5 text-sm font-medium", active ? "bg-brand/10 text-brand" : "text-gray-600")}>
                {item.label}
              </Link>
            );
          })}
        </nav>
      </header>
      <VerifyBanner />
      <main className="mx-auto max-w-5xl px-5 py-8">{children}</main>
    </div>
  );
}
