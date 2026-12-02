"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { NAV_ITEMS } from "@/components/layout/nav";
import { usePermissions } from "@/hooks/use-permissions";
import { cn } from "@/lib/utils";

export function Sidebar() {
  const pathname = usePathname();
  const { can } = usePermissions();
  return (
    <aside className="hidden w-56 shrink-0 border-r bg-muted/30 md:flex md:flex-col">
      <Link href="/dashboard" className="flex h-14 items-center border-b px-5 font-semibold tracking-tight">
        TalentFlow AI
      </Link>
      <nav aria-label="Main" className="flex flex-col gap-0.5 p-3">
        {NAV_ITEMS.filter((item) => !item.permission || can(item.permission)).map((item) => {
          const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
          if (!item.ready) {
            return (
              <span
                key={item.href}
                aria-disabled="true"
                className="flex items-center justify-between rounded-md px-3 py-2 text-sm text-muted-foreground/60"
              >
                {item.label}
                <span className="text-[10px] uppercase tracking-wide">soon</span>
              </span>
            );
          }
          return (
            <Link
              key={item.href}
              href={item.href}
              aria-current={active ? "page" : undefined}
              className={cn(
                "rounded-md px-3 py-2 text-sm transition-colors hover:bg-muted",
                active ? "bg-muted font-medium text-foreground" : "text-muted-foreground",
              )}
            >
              {item.label}
            </Link>
          );
        })}
      </nav>
    </aside>
  );
}
