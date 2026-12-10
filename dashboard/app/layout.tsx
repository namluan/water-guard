import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "WATER-GUARD — Capteurs en direct",
  description: "Courbes des capteurs du réseau d'eau simulé, en temps réel",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="fr">
      <body>{children}</body>
    </html>
  );
}
