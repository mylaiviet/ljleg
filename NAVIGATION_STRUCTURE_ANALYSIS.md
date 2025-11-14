# NAVIGATION ANALYSIS DOCUMENT

## 1. NAVIGATION COMPONENTS FOUND

Location: c:\credentialmate\frontend\components\dashboard\

Files:
1. dashboard-layout.tsx - MAIN NAVIGATION COMPONENT
   - Type: Client-side component ("use client")
   - Provides: Sidebar + Mobile hamburger menu
   - Width: 264px (w-64)
   - Theme: Dark slate (bg-slate-800, text-white)

2. dashboard-wrapper.tsx - COMPOSITION WRAPPER
   - Combines: ProtectedRoute + DashboardLayout
   - Client-side only (ssr: false)
   
3. dashboard-header.tsx - USER INFO HEADER
   - Shows: User name, email, logout button
   - Currently: Not used in main layout

## 2. CURRENT MENU BAR STRUCTURE

SIDEBAR NAVIGATION:
- Position: Fixed left side on desktop, overlay on mobile
- Navigation Items (all users):
  * Dashboard (Home icon)
  * Licenses (FileText icon)
  * CME Activities (Award icon)
  * My Documents (FolderOpen icon)
  * Upload Documents (Upload icon)
  * Compliance (BarChart3 icon)
  * State Requirements (BookOpen icon)
  
- Additional items for admin/delegate:
  * Admin (User icon) [inserted at position 4]
  
- Bottom section:
  * Settings (Settings icon)
  * User Profile Info
  * Logout Button

ACTIVE STYLING:
- Active: bg-slate-700 text-white font-medium
- Inactive: text-slate-300 hover:bg-slate-700/50
- Icons: h-5 w-5 with gap-3 spacing

MOBILE BEHAVIOR:
- Hamburger menu toggle button (top-0 left-0, bg-slate-800)
- Overlay sidebar slides in from left
- Menu closes on navigation or overlay click
- Uses translate-x animations

## 3. ALL PAGES IN APPLICATION

PUBLIC PAGES (No sidebar):
  / - Landing/Front Page (marketing)
  /login - Login form
  /register - Registration form

PROTECTED PAGES (With sidebar):
  /dashboard - Compliance Dashboard (HOME)
  /dashboard/licenses - License Management
  /dashboard/cme-activities - CME Tracking
  /dashboard/documents - Document Library
  /dashboard/documents/upload - Upload Interface
  /dashboard/documents/[id] - Document Detail (dynamic)
  /dashboard/compliance - Compliance Dashboard/Reporting
  /dashboard/document-review - Document Validation (hidden)
  /dashboard/settings - User Settings
  /dashboard/admin - Admin Dashboard (admin/delegate only)
  /dashboard/admin/delegation - Manage Delegations (admin/delegate)
  /dashboard/admin/state-requirements - State Requirements (all users)
  /dashboard/governance - Governance Dashboard (hidden)

Total Routes: 16 pages
Public: 3
Dashboard Protected: 13

## 4. FRONT PAGE VS LANDING PAGE DIFFERENCE

SAME PAGE:
- Front page = Landing page = / route
- Located at: c:\credentialmate\frontend\app\page.tsx

STRUCTURE:
1. Header Section
   - Sticky navbar with backdrop blur
   - Logo: FileCheck icon + "CredentialMate" gradient text
   - Nav links: Features, How It Works, Pricing (anchors)
   - Auth buttons: Log In, Get Started
   - Desktop only (hidden on mobile below md breakpoint)

2. Hero Section
   - Gradient background
   - Main headline: "Simplify CME & License Compliance"
   - CTA buttons: "Sign Up as Provider", "Request Admin Demo"

3. How It Works Section
   - 4 cards: Upload, AI Reads, Tracks, Notifies
   - With icons and descriptions

4. Features Section
   - 6 feature cards in 3-column layout
   - AI Document Parsing, Countdown Tracker, Analytics, etc.

5. Pricing Section
   - 3 pricing tiers (Individual, Team, Enterprise)
   - Feature comparison
   - "Most Popular" badge on Team tier

6. Security Footer
   - HIPAA, Encryption, SLA badges

KEY DIFFERENCE FROM DASHBOARD:
- NO SIDEBAR
- Marketing focused (features, pricing, CTAs)
- Anchor links for smooth scrolling
- Targets new users/prospects

## 5. TECHNICAL DETAILS

Framework: Next.js 14+ (App Router)
Styling: Tailwind CSS
Icons: lucide-react
State: React hooks (useState, usePathname, useAuth)

Client-side Rendering:
- All dashboard components marked "use client"
- DashboardLayout uses dynamic import with ssr: false
- Prevents hydration errors on page refresh

Responsive Design:
- Mobile-first approach
- lg: breakpoint for desktop layout
- Mobile sidebar: overlay pattern with z-50
- Main content: full width mobile, ml-64 desktop

Key Hooks:
- useAuth() - Get user info, logout
- usePathname() - Current route for active highlighting
- useState() - Mobile menu toggle

Navigation Detection:
- pathname === item.href for active state
- Automatic menu close on navigation

## 6. COMPLETE FILE STRUCTURE

c:\credentialmate\frontend\
├── app/
│   ├── page.tsx (Landing Page)
│   ├── layout.tsx (Root - Providers)
│   ├── login/page.tsx (Login)
│   ├── register/page.tsx (Register)
│   └── dashboard/
│       ├── layout.tsx (Dashboard wrapper)
│       ├── page.tsx (Dashboard home)
│       ├── licenses/page.tsx
│       ├── cme-activities/page.tsx
│       ├── documents/page.tsx
│       ├── documents/upload/page.tsx
│       ├── documents/[id]/page.tsx
│       ├── compliance/page.tsx
│       ├── document-review/page.tsx
│       ├── settings/page.tsx
│       ├── governance/page.tsx
│       └── admin/
│           ├── page.tsx
│           ├── delegation/page.tsx
│           └── state-requirements/page.tsx
└── components/
    ├── dashboard/
    │   ├── dashboard-layout.tsx (MAIN NAV)
    │   ├── dashboard-wrapper.tsx (WRAPPER)
    │   ├── dashboard-header.tsx (USER HEADER)
    │   └── governance/
    └── [other components...]

## 7. NAVIGATION SUMMARY

LANDING PAGE (Public):
- Header with navigation links
- Marketing content with CTAs
- Anchor-based internal navigation
- Links to /login and /register

AUTHENTICATED NAVIGATION (Dashboard):
- Persistent left sidebar
- 7-11 menu items (based on role)
- Active route highlighting
- Mobile overlay menu
- User profile in footer
- Settings and logout

ROLE-BASED ACCESS:
- Base users: See 7 menu items
- Admin/Delegate: See 8 items (includes Admin)
- All users: Can access Settings and State Requirements
