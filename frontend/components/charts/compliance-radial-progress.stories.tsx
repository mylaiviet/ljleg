import type { Meta, StoryObj } from '@storybook/react'
import { ComplianceRadialProgress } from './compliance-radial-progress'

const meta = {
  title: 'Charts/ComplianceRadialProgress',
  component: ComplianceRadialProgress,
  parameters: {
    layout: 'centered',
  },
  tags: ['autodocs'],
} satisfies Meta<typeof ComplianceRadialProgress>

export default meta
type Story = StoryObj<typeof meta>

export const Complete: Story = {
  args: {
    title: 'CME Credits',
    description: 'Annual requirement',
    completedCredits: 50,
    requiredCredits: 50,
    category: 'CME Credits',
  },
}

export const AlmostComplete: Story = {
  args: {
    title: 'CME Credits',
    description: 'Annual requirement',
    completedCredits: 45,
    requiredCredits: 50,
    category: 'CME Credits',
  },
}

export const InProgress: Story = {
  args: {
    title: 'CME Credits',
    description: 'Annual requirement',
    completedCredits: 30,
    requiredCredits: 50,
    category: 'CME Credits',
  },
}

export const LowProgress: Story = {
  args: {
    title: 'CME Credits',
    description: 'Annual requirement',
    completedCredits: 15,
    requiredCredits: 50,
    category: 'CME Credits',
  },
}

export const NoProgress: Story = {
  args: {
    title: 'CME Credits',
    description: 'Annual requirement',
    completedCredits: 0,
    requiredCredits: 50,
    category: 'CME Credits',
  },
}

export const CaliforniaOpioidHours: Story = {
  args: {
    title: 'California Opioid Hours',
    description: 'Required for CA renewal',
    completedCredits: 8,
    requiredCredits: 12,
    category: 'Opioid Hours',
  },
}
