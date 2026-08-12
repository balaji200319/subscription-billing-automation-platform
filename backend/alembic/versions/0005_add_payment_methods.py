"""add payment_methods table

Revision ID: 0005_add_payment_methods
Revises: 0004_add_invoices
Create Date: 2026-08-05 00:30:00.000000
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0005_add_payment_methods'
down_revision = '0004_add_invoices'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'payment_methods',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('customer_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('provider', sa.String(length=50), nullable=False),
        sa.Column('provider_customer_id', sa.String(length=255), nullable=True),
        sa.Column('token', sa.String(length=512), nullable=False),
        sa.Column('card_brand', sa.String(length=50), nullable=True),
        sa.Column('last4', sa.String(length=10), nullable=True),
        sa.Column('exp_month', sa.Integer(), nullable=True),
        sa.Column('exp_year', sa.Integer(), nullable=True),
        sa.Column('is_default', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )
    op.create_foreign_key('fk_payment_methods_customer', 'payment_methods', 'customers', ['customer_id'], ['id'], ondelete='CASCADE')


def downgrade():
    op.drop_constraint('fk_payment_methods_customer', 'payment_methods', type_='foreignkey')
    op.drop_table('payment_methods')
