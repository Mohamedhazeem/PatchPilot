const nextConfig = {
  output: "standalone",
  poweredByHeader: false,
  async rewrites() {
    return [{ source: "/backend/:path*", destination: `${process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000"}/:path*` }];
  },
};

export default nextConfig;