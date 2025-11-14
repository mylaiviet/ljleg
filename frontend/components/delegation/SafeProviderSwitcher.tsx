"use client";

import dynamic from "next/dynamic";
import { Skeleton } from "@/components/ui/skeleton";

/**
 * SafeProviderSwitcher
 * Hydration-safe dynamic import for ProviderSwitcher.
 * Renders a static skeleton during SSR, and loads the real component on the client.
 */
const ProviderSwitcher = dynamic(
  () => import("./provider-switcher").then((mod) => mod.ProviderSwitcher),
  {
    ssr: false,
    loading: () => (
      <div className="flex justify-end p-2">
        <Skeleton className="h-6 w-40 rounded-md" />
      </div>
    ),
  }
);

export function SafeProviderSwitcher() {
  return <ProviderSwitcher />;
}

export default SafeProviderSwitcher;

