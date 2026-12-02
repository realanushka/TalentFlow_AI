"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { useOrg } from "@/lib/org-context";
import {
  listNotifications,
  markAllNotificationsRead,
  markNotificationRead,
} from "@/services/applications";
import type { Notification } from "@/services/types";

function linkFor(n: Notification): string | null {
  if (n.payload.candidate_id) return `/candidates/${n.payload.candidate_id}`;
  if (n.type === "member.joined") return "/settings/team";
  return null;
}

export function NotificationBell() {
  const { activeOrg } = useOrg();
  const queryClient = useQueryClient();
  const [open, setOpen] = useState(false);
  const panel = useRef<HTMLDivElement>(null);
  const notifications = useQuery({
    queryKey: ["notifications", activeOrg?.organization_id],
    queryFn: listNotifications,
    enabled: !!activeOrg,
    refetchInterval: 30_000,
  });
  const refresh = () => queryClient.invalidateQueries({ queryKey: ["notifications"] });
  const markOne = useMutation({ mutationFn: markNotificationRead, onSuccess: refresh });
  const markAll = useMutation({ mutationFn: markAllNotificationsRead, onSuccess: refresh });

  useEffect(() => {
    if (!open) return;
    const close = (e: MouseEvent) => {
      if (panel.current && !panel.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, [open]);

  const unread = notifications.data?.unread_count ?? 0;

  return (
    <div ref={panel} className="relative">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        aria-label={`Notifications${unread ? `, ${unread} unread` : ""}`}
        className="relative rounded-md px-2 py-1 text-sm hover:bg-muted"
      >
        <span aria-hidden>🔔</span>
        {unread > 0 && (
          <span className="absolute -right-1 -top-1 min-w-4 rounded-full bg-primary px-1 text-center text-[10px] font-medium text-primary-foreground">
            {unread > 9 ? "9+" : unread}
          </span>
        )}
      </button>
      {open && (
        <div className="absolute right-0 z-20 mt-2 w-80 rounded-xl border bg-background shadow-lg">
          <div className="flex items-center justify-between border-b px-3 py-2">
            <span className="text-sm font-medium">Notifications</span>
            {unread > 0 && (
              <button type="button" className="text-xs text-muted-foreground hover:text-foreground" onClick={() => markAll.mutate()}>
                Mark all read
              </button>
            )}
          </div>
          <ul className="max-h-96 divide-y overflow-auto">
            {!notifications.data?.items.length && <li className="px-3 py-6 text-center text-sm text-muted-foreground">Nothing yet.</li>}
            {notifications.data?.items.map((n) => {
              const href = linkFor(n);
              const body = (
                <>
                  <p className={n.read_at ? "text-muted-foreground" : "font-medium"}>{n.message}</p>
                  <p className="text-xs text-muted-foreground">{new Date(n.created_at).toLocaleString()}</p>
                </>
              );
              return (
                <li key={n.id} className="px-3 py-2 text-sm">
                  {href ? (
                    <Link
                      href={href}
                      onClick={() => {
                        if (!n.read_at) markOne.mutate(n.id);
                        setOpen(false);
                      }}
                      className="block hover:underline"
                    >
                      {body}
                    </Link>
                  ) : (
                    body
                  )}
                </li>
              );
            })}
          </ul>
        </div>
      )}
    </div>
  );
}
