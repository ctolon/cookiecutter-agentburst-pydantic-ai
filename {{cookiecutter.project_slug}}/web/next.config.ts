import type { NextConfig } from "next";

const config: NextConfig = {
  output: "standalone",
  outputFileTracingRoot: __dirname,
  turbopack: { root: __dirname },
  poweredByHeader: false,
  reactStrictMode: true,
  // `next dev` and the Playwright run may each have their own build folder.
  distDir: process.env.NEXT_DIST_DIR ?? ".next",
};
export default config;
