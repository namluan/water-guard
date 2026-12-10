import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Image Docker légère : serveur Node autonome dans .next/standalone
  output: "standalone",
  cacheComponents: true,
  partialPrefetching: true,
  // Ne pas générer de fichier AGENTS.md dans le projet
  agentRules: false,
  experimental: {
    agentUpgrade: false,
  },
};

export default nextConfig;
