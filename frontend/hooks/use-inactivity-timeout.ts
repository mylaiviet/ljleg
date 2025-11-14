/**
 * Inactivity Timeout Hook
 *
 * Implements 15-minute inactivity timeout for HIPAA compliance.
 * Automatically logs out users after 15 minutes of inactivity.
 *
 * Tracks user activity through:
 * - Mouse movements and clicks
 * - Keyboard input
 * - Touch events
 * - Scroll events
 *
 * HIPAA Compliance: 45 CFR 164.308(a)(5)(ii)(D) - Automatic Logoff
 * Requirement: Terminate electronic session after predetermined time of inactivity
 *
 * Usage:
 * ```tsx
 * import { useInactivityTimeout } from '@/hooks/use-inactivity-timeout';
 *
 * function DashboardLayout() {
 *   useInactivityTimeout();
 *   return <div>...</div>;
 * }
 * ```
 */

import { useEffect, useRef } from 'react';
import { useRouter } from 'next/navigation';
import { logout } from '@/lib/auth';

// HIPAA requires automatic logoff after predetermined inactivity period
// Industry standard: 15 minutes
const INACTIVITY_TIMEOUT = 15 * 60 * 1000; // 15 minutes in milliseconds

export function useInactivityTimeout() {
  const router = useRouter();
  const timeoutRef = useRef<NodeJS.Timeout | null>(null);

  const resetTimeout = () => {
    // Clear existing timeout
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
    }

    // Set new timeout
    timeoutRef.current = setTimeout(async () => {
      console.log('Session timeout due to inactivity (15 minutes)');

      // Call logout function (which calls backend)
      await logout();

      // Redirect to login with reason parameter
      router.push('/login?reason=inactivity');
    }, INACTIVITY_TIMEOUT);
  };

  useEffect(() => {
    // Events that indicate user activity
    const events = [
      'mousedown',   // Mouse click
      'keydown',     // Keyboard input
      'scroll',      // Page scroll
      'touchstart',  // Touch screen interaction
      'click',       // Click event
      'mousemove'    // Mouse movement
    ];

    const handleActivity = () => {
      resetTimeout();
    };

    // Add event listeners for all activity types
    events.forEach(event => {
      document.addEventListener(event, handleActivity);
    });

    // Start initial timeout
    resetTimeout();

    // Cleanup on unmount
    return () => {
      if (timeoutRef.current) {
        clearTimeout(timeoutRef.current);
      }
      events.forEach(event => {
        document.removeEventListener(event, handleActivity);
      });
    };
  }, [router]);

  // No return value - this hook manages side effects only
}
