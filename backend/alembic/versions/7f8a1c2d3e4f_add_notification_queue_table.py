"""add_notification_queue_table

Revision ID: 7f8a1c2d3e4f
Revises: 11d8c9984bc6
Create Date: 2025-11-12 16:43:27.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '7f8a1c2d3e4f'
down_revision: Union[str, None] = '11d8c9984bc6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create notification status enum type (checkfirst=True to handle existing ENUMs)
    notification_status_enum = postgresql.ENUM(
        'queued', 'processing', 'sent', 'failed', 'bounced', 'complained', 'deferred', 'cancelled',
        name='notificationstatus',
        create_type=False
    )
    notification_status_enum.create(op.get_bind(), checkfirst=True)

    # Create notification type enum type (checkfirst=True to handle existing ENUMs)
    notification_type_enum = postgresql.ENUM(
        'license_expiration', 'cme_deadline', 'compliance_alert', 'password_reset',
        'account_security', 'system_alert', 'weekly_summary',
        name='notificationtype',
        create_type=False
    )
    notification_type_enum.create(op.get_bind(), checkfirst=True)

    # Create notification_queue table
    op.create_table(
        'notification_queue',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('notification_type', sa.Enum('license_expiration', 'cme_deadline', 'compliance_alert', 'password_reset', 'account_security', 'system_alert', 'weekly_summary', name='notificationtype'), nullable=False),
        sa.Column('template_id', sa.String(length=255), nullable=False),
        sa.Column('recipient_email', sa.String(length=255), nullable=False),
        sa.Column('subject', sa.String(length=255), nullable=False),
        sa.Column('context', postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default='{}'),
        sa.Column('status', sa.Enum('queued', 'processing', 'sent', 'failed', 'bounced', 'complained', 'deferred', 'cancelled', name='notificationstatus'), nullable=False, server_default='queued'),
        sa.Column('message_id', sa.String(length=255), nullable=True),
        sa.Column('retry_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('scheduled_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('sent_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('next_retry_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.CheckConstraint('retry_count >= 0', name='check_retry_count_non_negative'),
        sa.CheckConstraint('char_length(recipient_email) > 0', name='check_recipient_email_not_empty'),
    )

    # Create indexes for performance
    op.create_index('ix_notification_queue_user_id', 'notification_queue', ['user_id'])
    op.create_index('ix_notification_queue_notification_type', 'notification_queue', ['notification_type'])
    op.create_index('ix_notification_queue_status', 'notification_queue', ['status'])
    op.create_index('ix_notification_queue_recipient_email', 'notification_queue', ['recipient_email'])
    op.create_index('ix_notification_queue_message_id', 'notification_queue', ['message_id'])
    op.create_index('ix_notification_queue_scheduled_at', 'notification_queue', ['scheduled_at'])
    op.create_index('ix_notification_queue_created_at', 'notification_queue', ['created_at'])
    op.create_index('ix_notification_queue_status_scheduled_at', 'notification_queue', ['status', 'scheduled_at'])
    op.create_index('ix_notification_queue_user_id_status', 'notification_queue', ['user_id', 'status'])


def downgrade() -> None:
    # Drop indexes
    op.drop_index('ix_notification_queue_user_id_status', table_name='notification_queue')
    op.drop_index('ix_notification_queue_status_scheduled_at', table_name='notification_queue')
    op.drop_index('ix_notification_queue_created_at', table_name='notification_queue')
    op.drop_index('ix_notification_queue_scheduled_at', table_name='notification_queue')
    op.drop_index('ix_notification_queue_message_id', table_name='notification_queue')
    op.drop_index('ix_notification_queue_recipient_email', table_name='notification_queue')
    op.drop_index('ix_notification_queue_status', table_name='notification_queue')
    op.drop_index('ix_notification_queue_notification_type', table_name='notification_queue')
    op.drop_index('ix_notification_queue_user_id', table_name='notification_queue')

    # Drop table
    op.drop_table('notification_queue')

    # Drop enum types
    notification_type_enum = postgresql.ENUM(
        'license_expiration', 'cme_deadline', 'compliance_alert', 'password_reset',
        'account_security', 'system_alert', 'weekly_summary',
        name='notificationtype',
        create_type=False
    )
    notification_type_enum.drop(op.get_bind())

    notification_status_enum = postgresql.ENUM(
        'queued', 'processing', 'sent', 'failed', 'bounced', 'complained', 'deferred', 'cancelled',
        name='notificationstatus',
        create_type=False
    )
    notification_status_enum.drop(op.get_bind())
