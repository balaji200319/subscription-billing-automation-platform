"""add payment_retries table

Revision ID: 0006_add_payment_retries
Revises: 0005_add_payment_methods
Create Date: 2026-08-05 23:00:00.000000
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0006_add_payment_retries'
down_revision = '0005_add_payment_methods'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'payment_retries',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('payment_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('attempt', sa.Integer(), nullable=True),
        sa.Column('last_attempt_at', sa.DateTime(), nullable=True),
        sa.Column('next_attempt_at', sa.DateTime(), nullable=True),
        sa.Column('status', sa.String(length=50), nullable=True),
    )
    op.create_foreign_key('fk_payment_retries_payment', 'payment_retries', 'payments', ['payment_id'], ['id'], ondelete='CASCADE')


def downgrade():
    op.drop_constraint('fk_payment_retries_payment', 'payment_retries', type_='foreignkey')
    op.drop_table('payment_retries')
