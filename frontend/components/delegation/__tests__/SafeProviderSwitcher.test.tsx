import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, act, waitFor } from "@testing-library/react";

// Mock the ProviderSwitcher component
vi.mock("../provider-switcher", () => ({
  ProviderSwitcher: () => <div data-testid="mock-provider-switcher">Loaded ProviderSwitcher</div>,
}));

// Mock next/dynamic to simulate SSR and client behavior
let simulateLoading = true;

vi.mock("next/dynamic", () => {
  return {
    default: vi.fn((importFn, options) => {
      const LoadingComponent = options?.loading;
      
      const DynamicComponent = () => {
        const [Component, setComponent] = React.useState<React.ComponentType | null>(null);
        const [isLoading, setIsLoading] = React.useState(simulateLoading);
        
        React.useEffect(() => {
          // Simulate async component loading
          const loadComponent = async () => {
            await new Promise(resolve => setTimeout(resolve, 10));
            setIsLoading(false);
            const mod = await importFn();
            setComponent(() => mod.ProviderSwitcher);
          };
          loadComponent();
        }, []);
        
        if (isLoading && LoadingComponent) {
          return <LoadingComponent />;
        }
        
        if (!Component) {
          return LoadingComponent ? <LoadingComponent /> : null;
        }
        
        return <Component />;
      };
      
      return DynamicComponent;
    }),
  };
});

import { SafeProviderSwitcher } from "../SafeProviderSwitcher";

describe("SafeProviderSwitcher", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    simulateLoading = true;
  });

  it("renders a skeleton placeholder during SSR", () => {
    // Simulate SSR - should show loading skeleton
    render(<SafeProviderSwitcher />);
    // The skeleton should exist in the DOM (Skeleton component has role="status")
    expect(screen.getByRole("status")).toBeInTheDocument();
  });

  it("loads the real ProviderSwitcher component on client after hydration", async () => {
    // Act as if hydration happened - component should load
    await act(async () => {
      render(<SafeProviderSwitcher />);
    });
    
    // Wait for the dynamic component to load
    await waitFor(() => {
      expect(screen.getByTestId("mock-provider-switcher")).toBeInTheDocument();
    }, { timeout: 1000 });
  });
});

