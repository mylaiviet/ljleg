import type { Meta, StoryObj } from '@storybook/react'
import { Badge } from './badge'

const meta = {
  title: 'UI/Badge',
  component: Badge,
  parameters: {
    layout: 'centered',
  },
  tags: ['autodocs'],
  argTypes: {
    variant: {
      control: 'select',
      options: ['default', 'secondary', 'destructive', 'outline'],
      description: 'The visual style of the badge',
    },
  },
} satisfies Meta<typeof Badge>

export default meta
type Story = StoryObj<typeof meta>

export const Default: Story = {
  args: {
    children: 'Badge',
    variant: 'default',
  },
}

export const Secondary: Story = {
  args: {
    children: 'Secondary',
    variant: 'secondary',
  },
}

export const Destructive: Story = {
  args: {
    children: 'Destructive',
    variant: 'destructive',
  },
}

export const Outline: Story = {
  args: {
    children: 'Outline',
    variant: 'outline',
  },
}

export const AllVariants: Story = {
  render: () => (
    <div className="flex gap-2 flex-wrap">
      <Badge variant="default">Default</Badge>
      <Badge variant="secondary">Secondary</Badge>
      <Badge variant="destructive">Destructive</Badge>
      <Badge variant="outline">Outline</Badge>
    </div>
  ),
}

export const WithStatus: Story = {
  render: () => (
    <div className="flex gap-2 flex-col items-start">
      <div className="flex items-center gap-2">
        <Badge variant="default">Active</Badge>
        <span className="text-sm text-gray-600">Default variant for active status</span>
      </div>
      <div className="flex items-center gap-2">
        <Badge variant="secondary">Pending</Badge>
        <span className="text-sm text-gray-600">Secondary variant for pending status</span>
      </div>
      <div className="flex items-center gap-2">
        <Badge variant="destructive">Error</Badge>
        <span className="text-sm text-gray-600">Destructive variant for error status</span>
      </div>
      <div className="flex items-center gap-2">
        <Badge variant="outline">Draft</Badge>
        <span className="text-sm text-gray-600">Outline variant for draft status</span>
      </div>
    </div>
  ),
}
