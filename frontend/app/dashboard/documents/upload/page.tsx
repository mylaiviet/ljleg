"use client";

import BatchUploadPageContent from "./BatchUploadPageContent";

/**
 * Batch Document Upload Page
 *
 * Simplified structure - no need for ProtectedRoute or DashboardLayout wrappers.
 * The parent dashboard/layout.tsx handles both:
 * - SSR is disabled at the layout level
 * - ProtectedRoute wraps all dashboard routes
 * - DashboardLayout provides the common shell
 *
 * This prevents redundant wrappers and ensures clean component hierarchy.
 */
export default function BatchUploadPage() {
  return <BatchUploadPageContent />;
}

