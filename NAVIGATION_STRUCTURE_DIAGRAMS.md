# NAVIGATION STRUCTURE DIAGRAMS

## DASHBOARD LAYOUT - DESKTOP

Sidebar (264px) | Main Content Area
                |
Branding        |
Dashboard       | Page Content
Licenses        |
CME Activities  |
My Documents    |
Upload Documents|
Compliance      |
State Req's     |
[+ Admin]       |
Settings        |
User Info       |
Logout          |


## DASHBOARD LAYOUT - MOBILE

[CredentialMate] [Menu]

[Overlay Sidebar - slides in]
Sidebar items here

[Dark overlay]

[Main Content - Full width]


## NAVIGATION ITEMS

ALL USERS (7 menu items):
1. Dashboard - /dashboard
2. Licenses - /dashboard/licenses
3. CME Activities - /dashboard/cme-activities
4. My Documents - /dashboard/documents
5. Upload Documents - /dashboard/documents/upload
6. Compliance - /dashboard/compliance
7. State Requirements - /dashboard/admin/state-requirements

ADMIN/DELEGATE ONLY:
+ Admin - /dashboard/admin (inserted at position 4)
+ Delegation - /dashboard/admin/delegation
+ Provider Switcher (above main content)

ALL USERS (footer):
+ Settings - /dashboard/settings
+ Logout


## LANDING PAGE SECTIONS

Header (sticky)
  Logo | Nav Links | Auth Buttons

Hero Section
  Headline: Simplify CME & License Compliance
  CTAs: Sign Up, Request Demo

How It Works
  Upload -> AI Reads -> Tracks -> Notifies

Features (6 cards)
  AI Parsing, Countdown, Analytics, Notifications, Admin, HIPAA

Pricing (3 tiers)
  Individual $29, Team $99, Enterprise Custom

Security Footer
  HIPAA, 256-bit, 99.9% SLA


## ALL ROUTES (16 total)

PUBLIC (3):
/ - Landing Page
/login - Login
/register - Register

PROTECTED - STANDARD (8):
/dashboard - Dashboard
/dashboard/licenses - Licenses
/dashboard/cme-activities - CME
/dashboard/documents - Documents
/dashboard/documents/upload - Upload
/dashboard/documents/[id] - Detail
/dashboard/compliance - Compliance
/dashboard/settings - Settings

PROTECTED - ADMIN (2):
/dashboard/admin - Admin Dashboard
/dashboard/admin/delegation - Delegation

PROTECTED - STATE (1):
/dashboard/admin/state-requirements - State Requirements

PROTECTED - HIDDEN (2):
/dashboard/document-review - Document Review
/dashboard/governance - Governance


## STYLING

Sidebar:
- Background: bg-slate-800 (dark slate)
- Text: text-white
- Width: 264px (w-64)
- Icons: h-5 w-5

Navigation Items:
- Padding: px-4 py-3
- Spacing: space-y-2
- Gap: gap-3

Active State:
- Background: bg-slate-700
- Font: font-medium

Inactive State:
- Text: text-slate-300
- Hover: bg-slate-700/50

Mobile:
- Overlay from left with -translate-x-full
- Hamburger menu in top bar
- Black/50 overlay behind sidebar
