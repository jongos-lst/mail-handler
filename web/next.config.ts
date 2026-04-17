import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Pin Turbopack root to silence the multi-lockfile warning and make sure
  // builds always resolve modules from web/ even when run from the monorepo
  // root or a parent workspace.
  turbopack: {
    root: __dirname,
  },
};

export default nextConfig;
