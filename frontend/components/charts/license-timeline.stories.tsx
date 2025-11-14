import type { Meta, StoryObj } from '@storybook/react'
import { LicenseTimeline } from './license-timeline'
import { addDays, addMonths, subMonths } from 'date-fns'

const meta = {
  title: 'Charts/LicenseTimeline',
  component: LicenseTimeline,
  parameters: {
    layout: 'padded',
  },
  tags: ['autodocs'],
} satisfies Meta<typeof LicenseTimeline>

export default meta
type Story = StoryObj<typeof meta>

const today = new Date()

export const VariedExpirations: Story = {
  args: {
    licenses: [
      {
        state: 'CA',
        license_type: 'MD',
        expiration_date: addDays(today, 15).toISOString(), // Urgent
        status: 'active',
      },
      {
        state: 'NY',
        license_type: 'MD',
        expiration_date: addMonths(today, 2).toISOString(), // Soon
        status: 'active',
      },
      {
        state: 'TX',
        license_type: 'MD',
        expiration_date: addMonths(today, 8).toISOString(), // Good
        status: 'active',
      },
    ],
  },
}

export const AllUrgent: Story = {
  args: {
    licenses: [
      {
        state: 'CA',
        license_type: 'MD',
        expiration_date: addDays(today, 10).toISOString(),
        status: 'active',
      },
      {
        state: 'NY',
        license_type: 'MD',
        expiration_date: addDays(today, 20).toISOString(),
        status: 'active',
      },
      {
        state: 'TX',
        license_type: 'DO',
        expiration_date: addDays(today, 28).toISOString(),
        status: 'active',
      },
    ],
  },
}

export const AllGood: Story = {
  args: {
    licenses: [
      {
        state: 'CA',
        license_type: 'MD',
        expiration_date: addMonths(today, 6).toISOString(),
        status: 'active',
      },
      {
        state: 'NY',
        license_type: 'MD',
        expiration_date: addMonths(today, 10).toISOString(),
        status: 'active',
      },
      {
        state: 'TX',
        license_type: 'MD',
        expiration_date: addMonths(today, 18).toISOString(),
        status: 'active',
      },
    ],
  },
}

export const SingleLicense: Story = {
  args: {
    licenses: [
      {
        state: 'CA',
        license_type: 'MD',
        expiration_date: addMonths(today, 3).toISOString(),
        status: 'active',
      },
    ],
  },
}

export const ManyLicenses: Story = {
  args: {
    licenses: [
      { state: 'CA', license_type: 'MD', expiration_date: addMonths(today, 1).toISOString(), status: 'active' },
      { state: 'NY', license_type: 'MD', expiration_date: addMonths(today, 3).toISOString(), status: 'active' },
      { state: 'TX', license_type: 'MD', expiration_date: addMonths(today, 5).toISOString(), status: 'active' },
      { state: 'FL', license_type: 'MD', expiration_date: addMonths(today, 8).toISOString(), status: 'active' },
      { state: 'IL', license_type: 'DO', expiration_date: addMonths(today, 12).toISOString(), status: 'active' },
    ],
  },
}

export const Empty: Story = {
  args: {
    licenses: [],
  },
}
