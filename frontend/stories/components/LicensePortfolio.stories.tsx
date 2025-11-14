/**
 * License Portfolio Stories
 *
 * Storybook stories for the new License Portfolio components:
 * - LicensePortfolioCard
 * - LicenseTimeline
 * - LicenseExecutiveSummary
 *
 * These components are based on the ProductionProviderDashboard design.
 *
 * @author Claude Code
 * @session DASHBOARD-IMPROVEMENTS-001
 */

import type { Meta, StoryObj } from '@storybook/react'
import { LicensePortfolioCard } from '@/components/licenses/license-portfolio-card'
import { LicenseTimeline } from '@/components/licenses/license-timeline'
import { LicenseExecutiveSummary } from '@/components/licenses/license-executive-summary'
import type { License } from '@/lib/types'

// Mock data
const mockLicenses: License[] = [
  {
    id: 'license-001',
    user_id: 'user-001',
    state: 'CA',
    license_number: 'A123456',
    license_type: 'MD',
    issue_date: '2020-03-15',
    expiration_date: new Date(new Date().getTime() + 487 * 24 * 60 * 60 * 1000).toISOString().split('T')[0], // 487 days
    status: 'active',
    renewal_cycle_months: 24,
    metadata: null,
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z',
  },
  {
    id: 'license-002',
    user_id: 'user-001',
    state: 'TX',
    license_number: 'TX98765',
    license_type: 'MD',
    issue_date: '2021-06-01',
    expiration_date: new Date(new Date().getTime() + 35 * 24 * 60 * 60 * 1000).toISOString().split('T')[0], // 35 days - URGENT
    status: 'active',
    renewal_cycle_months: 12,
    metadata: null,
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z',
  },
  {
    id: 'license-003',
    user_id: 'user-001',
    state: 'NY',
    license_number: 'NY54321',
    license_type: 'MD',
    issue_date: '2019-09-10',
    expiration_date: new Date(new Date().getTime() + 602 * 24 * 60 * 60 * 1000).toISOString().split('T')[0], // 602 days
    status: 'active',
    renewal_cycle_months: 36,
    metadata: null,
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z',
  },
  {
    id: 'license-004',
    user_id: 'user-001',
    state: 'FL',
    license_number: 'FL11111',
    license_type: 'DO',
    issue_date: '2022-01-15',
    expiration_date: new Date(new Date().getTime() + 65 * 24 * 60 * 60 * 1000).toISOString().split('T')[0], // 65 days - WARNING
    status: 'active',
    renewal_cycle_months: 24,
    metadata: null,
    created_at: '2024-01-01T00:00:00Z',
    updated_at: '2024-01-01T00:00:00Z',
  },
]

// ============================================================================
// LicensePortfolioCard Stories
// ============================================================================

const cardMeta = {
  title: 'Components/License/Portfolio Card',
  component: LicensePortfolioCard,
  parameters: {
    layout: 'centered',
    docs: {
      description: {
        component:
          'License Portfolio Card displays a single license with urgency-based visual hierarchy. Shows expiration status prominently with action buttons.',
      },
    },
  },
  tags: ['autodocs'],
} satisfies Meta<typeof LicensePortfolioCard>

export default cardMeta

export const GoodStatus: StoryObj<typeof LicensePortfolioCard> = {
  args: {
    license: mockLicenses[0], // CA license with 487 days
    onRenew: () => alert('Renew clicked'),
    onEdit: () => alert('Edit clicked'),
    onDelete: () => alert('Delete clicked'),
  },
  parameters: {
    docs: {
      description: {
        story: 'License with good status (> 90 days until expiration)',
      },
    },
  },
}

export const WarningStatus: StoryObj<typeof LicensePortfolioCard> = {
  args: {
    license: mockLicenses[3], // FL license with 65 days
    onRenew: () => alert('Renew clicked'),
    onEdit: () => alert('Edit clicked'),
    onDelete: () => alert('Delete clicked'),
  },
  parameters: {
    docs: {
      description: {
        story: 'License with warning status (30-90 days until expiration)',
      },
    },
  },
}

export const CriticalStatus: StoryObj<typeof LicensePortfolioCard> = {
  args: {
    license: mockLicenses[1], // TX license with 35 days
    onRenew: () => alert('Renew clicked'),
    onEdit: () => alert('Edit clicked'),
    onDelete: () => alert('Delete clicked'),
  },
  parameters: {
    docs: {
      description: {
        story: 'License with critical status (< 30 days until expiration)',
      },
    },
  },
}

export const WithoutActions: StoryObj<typeof LicensePortfolioCard> = {
  args: {
    license: mockLicenses[0],
  },
  parameters: {
    docs: {
      description: {
        story: 'License card without action callbacks (read-only mode)',
      },
    },
  },
}

// ============================================================================
// LicenseTimeline Stories
// ============================================================================

const timelineMeta = {
  title: 'Components/License/Timeline',
  component: LicenseTimeline,
  parameters: {
    layout: 'padded',
    docs: {
      description: {
        component:
          'License Timeline displays licenses in chronological order by expiration date, showing renewal schedule for the next X months.',
      },
    },
  },
  tags: ['autodocs'],
} satisfies Meta<typeof LicenseTimeline>

export const TimelineDefault: StoryObj<typeof LicenseTimeline> = {
  args: {
    licenses: mockLicenses,
    monthsAhead: 12,
  },
  parameters: {
    docs: {
      description: {
        story: 'Timeline showing all licenses sorted by expiration date for the next 12 months',
      },
    },
  },
}

export const TimelineNextSixMonths: StoryObj<typeof LicenseTimeline> = {
  args: {
    licenses: mockLicenses,
    monthsAhead: 6,
  },
  parameters: {
    docs: {
      description: {
        story: 'Timeline showing licenses expiring in the next 6 months',
      },
    },
  },
}

export const TimelineEmpty: StoryObj<typeof LicenseTimeline> = {
  args: {
    licenses: [],
    monthsAhead: 12,
  },
  parameters: {
    docs: {
      description: {
        story: 'Empty state when no licenses are expiring soon',
      },
    },
  },
}

// ============================================================================
// LicenseExecutiveSummary Stories
// ============================================================================

const summaryMeta = {
  title: 'Components/License/Executive Summary',
  component: LicenseExecutiveSummary,
  parameters: {
    layout: 'padded',
    docs: {
      description: {
        component:
          'License Executive Summary displays high-level metrics for the license portfolio including health score, total licenses, and status breakdown.',
      },
    },
  },
  tags: ['autodocs'],
} satisfies Meta<typeof LicenseExecutiveSummary>

export const SummaryHealthy: StoryObj<typeof LicenseExecutiveSummary> = {
  args: {
    licenses: mockLicenses,
  },
  parameters: {
    docs: {
      description: {
        story: 'Summary with mostly healthy licenses (mix of good and warning status)',
      },
    },
  },
}

export const SummaryEmpty: StoryObj<typeof LicenseExecutiveSummary> = {
  args: {
    licenses: [],
  },
  parameters: {
    docs: {
      description: {
        story: 'Empty summary with no licenses',
      },
    },
  },
}

const allExpired = [
  {
    ...mockLicenses[0],
    expiration_date: new Date(new Date().getTime() - 10 * 24 * 60 * 60 * 1000).toISOString().split('T')[0], // 10 days ago
    status: 'expired' as const,
  },
  {
    ...mockLicenses[1],
    expiration_date: new Date(new Date().getTime() - 5 * 24 * 60 * 60 * 1000).toISOString().split('T')[0], // 5 days ago
    status: 'expired' as const,
  },
]

export const SummaryCritical: StoryObj<typeof LicenseExecutiveSummary> = {
  args: {
    licenses: allExpired,
  },
  parameters: {
    docs: {
      description: {
        story: 'Summary with expired licenses showing critical health status',
      },
    },
  },
}
