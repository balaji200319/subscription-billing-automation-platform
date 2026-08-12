"""initial

Revision ID: 0001_initial
Revises: 
Create Date: 2026-08-05 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa
import sqlalchemy.dialects.postgresql as psql

# revision identifiers, used by Alembic.
revision = '0001_initial'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # roles
    op.create_table(
        'roles',
        sa.Column('id', psql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('name', sa.String(length=50), nullable=False, unique=True),
        sa.Column('description', sa.String(length=255)),
    )

    # permissions
    op.create_table(
        'permissions',
        sa.Column('id', psql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('name', sa.String(length=100), nullable=False, unique=True),
        sa.Column('description', sa.String(length=255)),
    )

    # users
    op.create_table(
        'users',
        sa.Column('id', psql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('hashed_password', sa.String(length=255), nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default=sa.text('true')),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()')),
    )
    op.create_index('ix_users_email', 'users', ['email'], unique=False)

    # user_roles
    op.create_table(
        'user_roles',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('user_id', psql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('role_id', psql.UUID(as_uuid=True), sa.ForeignKey('roles.id', ondelete='CASCADE'), nullable=False),
    )

    # customers
    op.create_table(
        'customers',
        sa.Column('id', psql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('phone', sa.String(length=50)),
        sa.Column('billing_address', sa.Text()),
        sa.Column('country', sa.String(length=100)),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()')),
    )
    op.create_index('ix_customers_email', 'customers', ['email'], unique=False)

    # plans
    op.create_table(
        'plans',
        sa.Column('id', psql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('slug', sa.String(length=100), nullable=False, unique=True),
        sa.Column('description', sa.Text()),
        sa.Column('price', sa.Numeric(10,2), nullable=False),
        sa.Column('billing_cycle', sa.String(length=20), nullable=False),
        sa.Column('active', sa.Boolean(), server_default=sa.text('true')),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()')),
    )

    # subscriptions
    op.create_table(
        'subscriptions',
        sa.Column('id', psql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('customer_id', psql.UUID(as_uuid=True), sa.ForeignKey('customers.id', ondelete='CASCADE'), nullable=False),
        sa.Column('plan_id', psql.UUID(as_uuid=True), sa.ForeignKey('plans.id', ondelete='SET NULL'), nullable=True),
        sa.Column('status', sa.String(length=50), nullable=False, server_default='trialing'),
        sa.Column('trial_end', sa.DateTime(), nullable=True),
        sa.Column('start_date', sa.DateTime(), server_default=sa.text('now()')),
        sa.Column('end_date', sa.DateTime(), nullable=True),
        sa.Column('auto_renew', sa.Boolean(), server_default=sa.text('true')),
        sa.Column('cancel_at_period_end', sa.Boolean(), server_default=sa.text('false')),
    )

    # billing_cycles
    op.create_table(
        'billing_cycles',
        sa.Column('id', psql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('subscription_id', psql.UUID(as_uuid=True), sa.ForeignKey('subscriptions.id', ondelete='CASCADE'), nullable=False),
        sa.Column('period_start', sa.DateTime(), nullable=False),
        sa.Column('period_end', sa.DateTime(), nullable=False),
        sa.Column('due_date', sa.DateTime(), nullable=False),
        sa.Column('invoiced', sa.Boolean(), server_default=sa.text('false')),
    )

    # invoices
    op.create_table(
        'invoices',
        sa.Column('id', psql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('invoice_number', sa.String(length=50), nullable=False),
        sa.Column('customer_id', psql.UUID(as_uuid=True), sa.ForeignKey('customers.id', ondelete='SET NULL'), nullable=True),
        sa.Column('subscription_id', psql.UUID(as_uuid=True), sa.ForeignKey('subscriptions.id', ondelete='SET NULL'), nullable=True),
        sa.Column('issued_at', sa.DateTime(), server_default=sa.text('now()')),
        sa.Column('due_date', sa.DateTime(), nullable=True),
        sa.Column('subtotal', sa.Numeric(10,2), server_default='0'),
        sa.Column('tax', sa.Numeric(10,2), server_default='0'),
        sa.Column('discount', sa.Numeric(10,2), server_default='0'),
        sa.Column('total', sa.Numeric(10,2), server_default='0'),
        sa.Column('status', sa.String(length=50), server_default='pending'),
    )
    op.create_index('ix_invoices_invoice_number', 'invoices', ['invoice_number'], unique=False)

    # invoice_items
    op.create_table(
        'invoice_items',
        sa.Column('id', psql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('invoice_id', psql.UUID(as_uuid=True), sa.ForeignKey('invoices.id', ondelete='CASCADE'), nullable=False),
        sa.Column('description', sa.String(length=255), nullable=False),
        sa.Column('quantity', sa.Integer(), server_default='1'),
        sa.Column('unit_price', sa.Numeric(10,2), nullable=False),
        sa.Column('total', sa.Numeric(10,2), nullable=False),
    )

    # payments
    op.create_table(
        'payments',
        sa.Column('id', psql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('invoice_id', psql.UUID(as_uuid=True), sa.ForeignKey('invoices.id', ondelete='SET NULL'), nullable=True),
        sa.Column('amount', sa.Numeric(10,2), nullable=False),
        sa.Column('currency', sa.String(length=10), server_default='USD'),
        sa.Column('status', sa.String(length=50), server_default='pending'),
        sa.Column('provider', sa.String(length=50)),
        sa.Column('provider_txn_id', sa.String(length=255)),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()')),
    )

    # payment_retries
    op.create_table(
        'payment_retries',
        sa.Column('id', psql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('payment_id', psql.UUID(as_uuid=True), sa.ForeignKey('payments.id', ondelete='CASCADE'), nullable=False),
        sa.Column('attempt', sa.Integer(), server_default='1'),
        sa.Column('last_attempt_at', sa.DateTime(), nullable=True),
        sa.Column('next_attempt_at', sa.DateTime(), nullable=True),
        sa.Column('status', sa.String(length=50), server_default='scheduled'),
    )

    # notifications
    op.create_table(
        'notifications',
        sa.Column('id', psql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', psql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('customer_id', psql.UUID(as_uuid=True), sa.ForeignKey('customers.id', ondelete='SET NULL'), nullable=True),
        sa.Column('type', sa.String(length=100)),
        sa.Column('payload', sa.Text()),
        sa.Column('read', sa.Boolean(), server_default=sa.text('false')),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()')),
    )

    # email_logs
    op.create_table(
        'email_logs',
        sa.Column('id', psql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('to', sa.String(length=255), nullable=False),
        sa.Column('subject', sa.String(length=255)),
        sa.Column('body', sa.Text()),
        sa.Column('sent_at', sa.DateTime(), nullable=True),
        sa.Column('status', sa.String(length=50), server_default='pending'),
    )

    # audit_logs
    op.create_table(
        'audit_logs',
        sa.Column('id', psql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('actor_id', psql.UUID(as_uuid=True), nullable=True),
        sa.Column('action', sa.String(length=255), nullable=False),
        sa.Column('resource', sa.String(length=255)),
        sa.Column('detail', sa.Text()),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()')),
    )

    # system_settings
    op.create_table(
        'system_settings',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('key', sa.String(length=255), nullable=False, unique=True),
        sa.Column('value', sa.Text()),
        sa.Column('description', sa.String(length=255)),
    )


def downgrade():
    op.drop_table('system_settings')
    op.drop_table('audit_logs')
    op.drop_table('email_logs')
    op.drop_table('notifications')
    op.drop_table('payment_retries')
    op.drop_table('payments')
    op.drop_table('invoice_items')
    op.drop_index('ix_invoices_invoice_number', table_name='invoices')
    op.drop_table('invoices')
    op.drop_table('billing_cycles')
    op.drop_table('subscriptions')
    op.drop_table('plans')
    op.drop_index('ix_customers_email', table_name='customers')
    op.drop_table('customers')
    op.drop_table('user_roles')
    op.drop_index('ix_users_email', table_name='users')
    op.drop_table('users')
    op.drop_table('permissions')
    op.drop_table('roles')
