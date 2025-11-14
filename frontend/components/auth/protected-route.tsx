"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/hooks/use-auth";
import { LoadingSpinner } from "@/components/ui/loading";

/**
 * Protected route wrapper component.
 * Ensures consistent structure between SSR and client hydration.
 */
export function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { user, isLoading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!isLoading && !user) {
      router.push("/login");
    }
  }, [user, isLoading, router]);

  // 🧩 Fix #1: Always return a consistent wrapper.
  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <LoadingSpinner />
      </div>
    );
  }

  // 🧩 Fix #2: Render a placeholder div during SSR or redirect,
  // not `null`, to keep the structure consistent.
  if (!user) {
    return <div className="min-h-screen bg-gray-50" />;
  }

  return <>{children}</>;
}
