"use client";

import { useAuth } from "@/hooks/use-auth";
import { useInactivityTimeout } from "@/hooks/use-inactivity-timeout";
import { Button } from "@/components/ui/button";
import {
  LogOut,
  User,
  Home,
  FileText,
  Award,
  BarChart3,
  Menu,
  X,
  BookOpen,
  Settings,
  Upload,
  FolderOpen,
  ArrowLeft,
} from "lucide-react";
import { SafeProviderSwitcher } from "@/components/delegation/SafeProviderSwitcher";
import { MockDataBanner } from "@/components/system/mock-data-banner";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { cn } from "@/lib/utils";
import Image from "next/image";

/**
 * Navigation item type
 */
interface NavItem {
  name: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
}

/**
 * Get navigation items based on user role
 */
function getNavItems(userRole?: string): NavItem[] {
  const baseItems: NavItem[] = [
    { name: "Dashboard", href: "/dashboard", icon: Home },
    { name: "Licenses", href: "/dashboard/licenses", icon: FileText },
    { name: "CME Activities", href: "/dashboard/cme-activities", icon: Award },
    { name: "My Documents", href: "/dashboard/documents", icon: FolderOpen },
    { name: "Upload Documents", href: "/dashboard/documents/upload", icon: Upload },
    { name: "Compliance", href: "/dashboard/compliance", icon: BarChart3 },
    { name: "State Requirements", href: "/dashboard/admin/state-requirements", icon: BookOpen },
  ];

  // Add admin/delegate navigation
  if (userRole === "admin" || userRole === "delegate") {
    baseItems.splice(4, 0, {
      name: "Admin",
      href: "/dashboard/admin",
      icon: User,
    });
  }

  return baseItems;
}

/**
 * Dashboard layout component.
 * Provides consistent layout and safe hydration.
 */
export function DashboardLayout({ children }: { children: React.ReactNode }) {
  const { user, logout } = useAuth();
  const pathname = usePathname();
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);
  const navItems = getNavItems(user?.role);

  // Enable HIPAA-compliant 15-minute inactivity timeout (HIPAA-005)
  // Automatically logs out users after 15 minutes of inactivity
  useInactivityTimeout();

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      {/* --- Mobile Navbar --- */}
      <div className="lg:hidden fixed top-0 left-0 right-0 bg-slate-800 text-white p-4 z-40 flex items-center justify-between">
        <Link href="/" className="flex items-center gap-2 h-10 hover:opacity-80 transition-opacity">
          <Image
            src="/credM-Kang-v4.png"
            alt="CredentialMate Logo"
            width={40}
            height={40}
            className="h-full w-auto object-contain"
            unoptimized
          />
          <Image
            src="/CredM-title.png"
            alt="CredentialMate"
            width={150}
            height={40}
            className="h-full w-auto object-contain"
            unoptimized
          />
        </Link>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => setIsMobileMenuOpen(!isMobileMenuOpen)}
          className="text-white hover:bg-slate-700"
        >
          {isMobileMenuOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
        </Button>
      </div>

      {/* --- Sidebar --- */}
      <aside
        className={cn(
          "fixed top-0 left-0 h-full bg-slate-800 text-white w-64 flex flex-col z-50 transition-transform duration-300",
          "lg:translate-x-0",
          isMobileMenuOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        )}
      >
        <Link href="/" className="block py-7 px-6 border-b border-slate-700 bg-[#d4e3f0] hover:bg-[#e0ecf7] transition-colors">
          <div className="flex flex-col items-center">
            <div className="flex items-center gap-2 mb-1">
              <Image
                src="/credM-Kang-v4.png"
                alt="CredentialMate Logo"
                width={40}
                height={40}
                className="h-10 w-auto object-contain flex-shrink-0"
                unoptimized
              />
              <Image
                src="/CredM-title.png"
                alt="CredentialMate"
                width={67}
                height={19}
                className="h-5 w-auto object-contain flex-shrink-0"
                unoptimized
              />
            </div>
            <p className="text-xs text-[#1e2b3a] mt-1">HIPAA-Compliant Platform</p>
          </div>
        </Link>

        <nav className="flex-1 p-4 space-y-2 overflow-y-auto">
          {/* Back to Landing Page Link */}
          <Link
            href="/"
            onClick={() => setIsMobileMenuOpen(false)}
            className="flex items-center gap-3 px-4 py-3 rounded-lg transition-colors text-slate-300 hover:bg-slate-700/50 hover:text-white border-b border-slate-700 mb-2"
          >
            <ArrowLeft className="h-5 w-5" />
            <span>Back to Home</span>
          </Link>

          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setIsMobileMenuOpen(false)}
                className={cn(
                  "flex items-center gap-3 px-4 py-3 rounded-lg transition-colors",
                  isActive
                    ? "bg-slate-700 text-white font-medium"
                    : "text-slate-300 hover:bg-slate-700/50 hover:text-white"
                )}
              >
                <Icon className="h-5 w-5" />
                <span>{item.name}</span>
              </Link>
            );
          })}
        </nav>

        {/* --- User Info & Settings --- */}
        <div className="p-4 border-t border-slate-700">
          <div className="flex items-center gap-3 mb-3 px-2">
            <div className="bg-slate-700 p-2 rounded-full">
              <User className="h-4 w-4" />
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-sm font-medium truncate">
                {user?.first_name} {user?.last_name}
              </p>
              <p className="text-xs text-slate-400 truncate">{user?.email}</p>
            </div>
          </div>

          <Link
            href="/dashboard/settings"
            onClick={() => setIsMobileMenuOpen(false)}
            className={cn(
              "flex items-center gap-3 px-4 py-3 rounded-lg transition-colors mb-2",
              pathname === "/dashboard/settings"
                ? "bg-slate-700 text-white font-medium"
                : "text-slate-300 hover:bg-slate-700/50 hover:text-white"
            )}
          >
            <Settings className="h-5 w-5" />
            <span>Settings</span>
          </Link>

          <Button
            variant="outline"
            onClick={logout}
            className="w-full bg-slate-700 border-slate-600 text-white hover:bg-slate-600 hover:text-white"
          >
            <LogOut className="mr-2 h-4 w-4" />
            Logout
          </Button>
        </div>
      </aside>

      {/* --- Mobile Overlay --- */}
      {isMobileMenuOpen && (
        <div
          className="lg:hidden fixed inset-0 bg-black/50 z-40"
          onClick={() => setIsMobileMenuOpen(false)}
        />
      )}

      {/* --- Main Content --- */}
      <main className="lg:ml-64 pt-16 lg:pt-0 flex-1 flex flex-col">
        {/* Mock Data Warning Banner */}
        <div className="px-4 pt-4 lg:px-6">
          <MockDataBanner />
        </div>

        {/* Admin/Delegate Provider Switcher (client-only section) */}
        {(user?.role === "delegate" || user?.role === "admin") && (
          <div
            className="bg-slate-50 border-b border-slate-200 px-4 py-2"
            suppressHydrationWarning
          >
            <div className="container mx-auto flex justify-end">
              {/* ProviderSwitcher safely mounts client-side */}
              <SafeProviderSwitcher />
            </div>
          </div>
        )}

        {/* Children content */}
        <div className="flex-1 min-h-screen" suppressHydrationWarning>
          {children}
        </div>
      </main>
    </div>
  );
}
