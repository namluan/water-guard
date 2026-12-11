"use client";

// En-tête commun aux pages du dashboard : titre, onglets, et à droite ce que la page y met (état de connexion).

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

const PAGES = [
  { href: "/", label: "Capteurs en direct" },
  { href: "/reseau", label: "Réseau et capteurs" },
];

export default function Header({ children }: Readonly<{ children?: ReactNode }>) {
  const pathname = usePathname();
  return (
    <header className="header">
      <h1>WATER-GUARD</h1>
      <nav>
        {PAGES.map(({ href, label }) => (
          <Link key={href} href={href} className={pathname === href ? "actif" : undefined}>
            {label}
          </Link>
        ))}
      </nav>
      {children}
    </header>
  );
}
