/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  typescript: {
    ignoreBuildErrors: false,
  },
  eslint: {
    ignoreDuringBuilds: true, // Temporarily ignore lint errors to get dev server running
  },
  // Enable experimental features for faster dev experience
  experimental: {
    // Turbopack is Next.js's new bundler (faster than Webpack)
    // Note: Use `next dev --turbo` to enable
    // turbopack: true, // Uncomment when stable
  },
  // Optimize for development
  webpack: (config, { dev, isServer }) => {
    if (dev && !isServer) {
      // Enable faster refresh
      config.watchOptions = {
        poll: 1000, // Check for changes every second
        aggregateTimeout: 300, // Delay rebuild after change
      }
    }
    return config
  },
}

module.exports = nextConfig
