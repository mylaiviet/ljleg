"use client";

import { ReactNode } from "react";
import { ProtectedRoute } from "@/components/auth/protected-route";
import { DashboardLayout } from "@/components/dashboard/dashboard-layout";

/**
 * Dashboard Wrapper Component
 *
 * Combines ProtectedRoute and DashboardLayout into a single wrapper.
 * This component is dynamically imported with ssr: false in the layout
 * to ensure the entire dashboard is client-side only.
 *
 * This prevents hydration errors on page refresh by ensuring no SSR happens.
 */
export default function DashboardWrapper({ children }: { children: ReactNode }) {
  return (
    <ProtectedRoute>
      <DashboardLayout>{children}</DashboardLayout>
    </ProtectedRoute>
  );
}
