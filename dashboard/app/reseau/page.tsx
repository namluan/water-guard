import type { Metadata } from "next";

import NetworkMap from "./network-map";

export const metadata: Metadata = {
  title: "WATER-GUARD — Réseau et capteurs",
  description: "Schéma du réseau d'eau simulé et emplacement des 11 capteurs",
};

export default function Page() {
  return <NetworkMap />;
}
