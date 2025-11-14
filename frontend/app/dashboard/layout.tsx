/**
 * Dashboard Layout (Hydration-Safe)
 * ----------------------------------
 * This layout intentionally disables SSR and caching.
 * All dashboard routes (including nested pages like /documents/upload)
 * are rendered fully on the client to avoid SSR/client DOM mismatches
 * caused by authentication checks, environment-dependent hooks, and dynamic content.
 *
 * Next.js 14+ Best Practice:
 * Use client-only rendering for protected, interactive dashboards.
 */

// Server-side configuration exports
export const dynamic = "force-dynamic";      // Always render on demand
export const revalidate = 0;                 // Never cache responses
export const fetchCache = "force-no-store";  // Disable fetch caching

import dynamicImport from "next/dynamic";
import { ReactNode } from "react";
import { LoadingSpinner } from "@/components/ui/loading";

/**
 * Dynamically import the dashboard wrapper with ssr: false
 * This ensures the entire dashboard renders only on the client
 */
const DashboardWrapper = dynamicImport(
  () => import("@/components/dashboard/dashboard-wrapper"),
  {
    ssr: false,
    loading: () => (
      <div className="min-h-screen flex items-center justify-center">
        <LoadingSpinner />
      </div>
    ),
  }
);

/**
 * Dashboard root layout that enforces client-side only rendering
 */
export default function DashboardRootLayout({ children }: { children: ReactNode }) {
  return <DashboardWrapper>{children}</DashboardWrapper>;
}
