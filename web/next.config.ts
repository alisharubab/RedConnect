import type { NextConfig } from "next";

// The browser talks to /api/v1/* on the web origin; Next forwards it to the FastAPI server.
// Same origin means the httpOnly session cookies just work and no CORS is needed.
const API = process.env.API_INTERNAL_URL ?? "http://127.0.0.1:8000";

const config: NextConfig = {
  async rewrites() {
    return [{ source: "/api/v1/:path*", destination: `${API}/api/v1/:path*` }];
  },
};
export default config;
