import type { Meta, StoryObj } from '@storybook/react'
import { ComplianceTrend } from './compliance-trend'

const meta = {
  title: 'Charts/ComplianceTrend',
  component: ComplianceTrend,
  parameters: {
    layout: 'padded',
  },
  tags: ['autodocs'],
} satisfies Meta<typeof ComplianceTrend>

export default meta
type Story = StoryObj<typeof meta>

export const SixMonths: Story = {
  args: {
    months: 6,
  },
}

export const TwelveMonths: Story = {
  args: {
    months: 12,
  },
}

export const CustomData: Story = {
  args: {
    data: [
      { month: 'Jan 2025', cmeCredits: 5, licensesActive: 3, complianceScore: 65 },
      { month: 'Feb 2025', cmeCredits: 12, licensesActive: 3, complianceScore: 75 },
      { month: 'Mar 2025', cmeCredits: 18, licensesActive: 3, complianceScore: 85 },
      { month: 'Apr 2025', cmeCredits: 25, licensesActive: 3, complianceScore: 90 },
      { month: 'May 2025', cmeCredits: 35, licensesActive: 3, complianceScore: 95 },
      { month: 'Jun 2025', cmeCredits: 50, licensesActive: 3, complianceScore: 100 },
    ],
  },
}

export const ImprovingTrend: Story = {
  args: {
    data: [
      { month: 'Jan 2025', cmeCredits: 5, licensesActive: 2, complianceScore: 60 },
      { month: 'Feb 2025', cmeCredits: 10, licensesActive: 2, complianceScore: 70 },
      { month: 'Mar 2025', cmeCredits: 18, licensesActive: 3, complianceScore: 80 },
      { month: 'Apr 2025', cmeCredits: 28, licensesActive: 3, complianceScore: 90 },
    ],
  },
}

export const DecliningTrend: Story = {
  args: {
    data: [
      { month: 'Jan 2025', cmeCredits: 40, licensesActive: 3, complianceScore: 95 },
      { month: 'Feb 2025', cmeCredits: 35, licensesActive: 3, complianceScore: 85 },
      { month: 'Mar 2025', cmeCredits: 25, licensesActive: 2, complianceScore: 75 },
      { month: 'Apr 2025', cmeCredits: 15, licensesActive: 2, complianceScore: 65 },
    ],
  },
}

export const Empty: Story = {
  args: {
    data: [],
  },
}
