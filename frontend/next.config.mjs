/** @type {import('next').NextConfig} */
const normalizeOrigin = (value = "") =>
  value.endsWith("/") ? value.slice(0, -1) : value;

const proxyTarget = normalizeOrigin(
  process.env.API_PROXY_TARGET ??
    process.env.NEXT_PUBLIC_API_BASE ??
    "http://localhost:8000"
);

const nextConfig = {
  reactStrictMode: true,
  experimental: {
    typedRoutes: true,
  },
  async rewrites() {
    return [
      {
        source: "/backend/:path*",
        destination: `${proxyTarget}/:path*`,
      },
    ];
  },
};

export default nextConfig;

