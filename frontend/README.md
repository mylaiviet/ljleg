# CredentialMate Frontend

Next.js 15 frontend application for CredentialMate.

## Tech Stack

- **Framework**: Next.js 15 (App Router)
- **Language**: TypeScript
- **Styling**: Tailwind CSS
- **Components**: shadcn/ui (Radix UI primitives)
- **State Management**: TanStack Query (React Query)
- **Markdown**: react-markdown with remark-gfm

## Getting Started

### Prerequisites

- Node.js 20+ 
- npm or yarn

### Installation

```bash
cd frontend
npm install
```

### Development

Start the development server:

```bash
npm run dev
```

The application will be available at [http://localhost:3000](http://localhost:3000)

### Build

Build for production:

```bash
npm run build
npm start
```

### Type Checking

Run TypeScript type checking:

```bash
npm run type-check
```

### Linting

Run ESLint:

```bash
npm run lint
```

## Project Structure

```
frontend/
├── app/                    # Next.js App Router pages
│   ├── dashboard/         # Dashboard pages
│   │   └── governance/    # Governance dashboard
│   ├── layout.tsx         # Root layout
│   └── page.tsx           # Home page (redirects to dashboard)
├── components/             # React components
│   ├── dashboard/         # Dashboard-specific components
│   ├── providers/         # Context providers
│   └── ui/                # shadcn/ui components
├── hooks/                 # Custom React hooks
├── lib/                   # Utility functions
└── public/                # Static assets
```

## Environment Variables

Create a `.env.local` file:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## API Integration

The frontend consumes the FastAPI backend at `http://localhost:8000`.

### Governance API Endpoints

- `GET /api/governance` - All governance data
- `GET /api/governance/changes` - Change dashboard
- `GET /api/governance/risks` - Risk register
- `GET /api/governance/security` - Security checklist
- `GET /api/governance/ownership` - Agent ownership
- `GET /api/governance/contracts` - API contract versions
- `GET /api/governance/sync-status` - Run sync checker

See `lib/api.ts` for API configuration.

## Component Guidelines

### Creating New Components

1. Use TypeScript with strict types
2. Add JSDoc comments for complex logic
3. Follow shadcn/ui patterns for UI components
4. Use Tailwind CSS for styling
5. Ensure accessibility (ARIA labels, keyboard navigation)

### Data Fetching

Use TanStack Query hooks in `hooks/` directory:

```typescript
import { useGovernanceData } from "@/hooks/use-governance"

function MyComponent() {
  const { data, isLoading, error } = useGovernanceData()
  // ...
}
```

### Styling

- Use Tailwind utility classes
- Follow mobile-first responsive design
- Use design tokens from `tailwind.config.ts`
- Use `cn()` utility for conditional classes

## Accessibility

All components must meet WCAG 2.1 AA standards:

- ARIA labels for interactive elements
- Keyboard navigation support
- Focus states visible
- Color contrast compliant
- Screen reader friendly

## Browser Support

- Chrome (latest)
- Firefox (latest)
- Safari (latest)
- Edge (latest)

## Development Notes

- Components are client-side by default (use `"use client"` directive)
- Server components are used for static content
- API calls use TanStack Query for caching and refetching
- Markdown content is rendered with react-markdown
