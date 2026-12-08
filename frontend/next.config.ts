import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Emits .next/standalone with a minimal server.js for the Docker image.
  output: "standalone",
  images: {
    // Only the hosts we actually render thumbnails/avatars from.
    remotePatterns: [
      { protocol: "https", hostname: "**.ytimg.com" },
      { protocol: "https", hostname: "**.googleusercontent.com" },
      { protocol: "https", hostname: "**.cdninstagram.com" },
      { protocol: "https", hostname: "**.fbcdn.net" },
      { protocol: "https", hostname: "**.licdn.com" },
    ],
  },
  allowedDevOrigins: ["*"],
};

export default nextConfig;
