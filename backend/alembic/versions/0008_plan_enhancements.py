"""plan enhancements

Revision ID: 0008_plan_enhancements
Revises: 0007_add_api_keys
Create Date: 2026-08-07 10:00:00.000000
"""
from alembic import op
import sqlalchemy as sa
import sqlalchemy.dialects.postgresql as psql

# revision identifiers, used by Alembic.
revision = '0008_plan_enhancements'
down_revision = '0007_add_api_keys'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('plans', sa.Column('archived', sa.Boolean(), server_default=sa.text('false'), nullable=False))
    op.add_column('plans', sa.Column('visibility', sa.String(length=20), server_default=sa.text("'public'"), nullable=False))
    op.add_column('plans', sa.Column('trial_days', sa.Integer(), server_default='0', nullable=False))
    op.add_column('plans', sa.Column('setup_fee', sa.Numeric(10,2), server_default='0', nullable=False))
    op.add_column('plans', sa.Column('version', sa.Integer(), server_default='1', nullable=False))
    op.add_column('plans', sa.Column('feature_limits', sa.JSON(), server_default=sa.text("'{}'::json"), nullable=False))
    op.add_column('plans', sa.Column('user_limit', sa.Integer(), nullable=True))
    op.add_column('plans', sa.Column('storage_limit', sa.Integer(), nullable=True))
    op.add_column('plans', sa.Column('api_limit', sa.Integer(), nullable=True))
    op.add_column('plans', sa.Column('addons', sa.JSON(), server_default=sa.text("'[]'::json"), nullable=False))
    op.add_column('plans', sa.Column('optional_features', sa.JSON(), server_default=sa.text("'[]'::json"), nullable=False))

    op.create_table(
        'plan_versions',
        sa.Column('id', psql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('plan_id', psql.UUID(as_uuid=True), sa.ForeignKey('plans.id', ondelete='CASCADE'), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('slug', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text()),
        sa.Column('price', sa.Numeric(10,2), nullable=False),
        sa.Column('setup_fee', sa.Numeric(10,2), server_default='0', nullable=False),
        sa.Column('billing_cycle', sa.String(length=20), nullable=False),
        sa.Column('trial_days', sa.Integer(), server_default='0', nullable=False),
        sa.Column('active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
        sa.Column('archived', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        sa.Column('visibility', sa.String(length=20), server_default=sa.text("'public'"), nullable=False),
        sa.Column('feature_limits', sa.JSON(), server_default=sa.text("'{}'::json"), nullable=False),
        sa.Column('user_limit', sa.Integer(), nullable=True),
        sa.Column('storage_limit', sa.Integer(), nullable=True),
        sa.Column('api_limit', sa.Integer(), nullable=True),
        sa.Column('addons', sa.JSON(), server_default=sa.text("'[]'::json"), nullable=False),
        sa.Column('optional_features', sa.JSON(), server_default=sa.text("'[]'::json"), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()')),
    )
    op.create_index('ix_plan_versions_plan_id', 'plan_versions', ['plan_id'], unique=False)


def downgrade():
    op.drop_index('ix_plan_versions_plan_id', table_name='plan_versions')
    op.drop_table('plan_versions')
    op.drop_column('plans', 'optional_features')
    op.drop_column('plans', 'addons')
    op.drop_column('plans', 'api_limit')
    op.drop_column('plans', 'storage_limit')
    op.drop_column('plans', 'user_limit')
    op.drop_column('plans', 'feature_limits')
    op.drop_column('plans', 'version')
    op.drop_column('plans', 'setup_fee')
    op.drop_column('plans', 'trial_days')
    op.drop_column('plans', 'visibility')
    op.drop_column('plans', 'archived')
