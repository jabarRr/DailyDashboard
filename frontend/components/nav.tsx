"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const tabs = [
  { href: "/", label: "Schedule" },
  { href: "/shifts", label: "Shifts" },
  { href: "/activities", label: "Activities" },
  { href: "/settings", label: "Settings" },
] as const;

export function Nav() {
  const path = usePathname();
  if (path === "/login") return null;
  return (
    <nav
      aria-label="Main"
      className="fixed inset-x-0 bottom-0 z-10 border-t border-line bg-card pb-[env(safe-area-inset-bottom)] md:top-0 md:bottom-auto md:border-t-0 md:border-b md:pb-0"
    >
      <ul className="mx-auto flex max-w-xl">
        {tabs.map(({ href, label }) => (
          <li key={href} className="flex-1">
            <Link
              href={href}
              aria-current={path === href ? "page" : undefined}
              className="flex h-14 items-center justify-center text-sm text-muted aria-[current=page]:font-semibold aria-[current=page]:text-accent"
            >
              {label}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}
