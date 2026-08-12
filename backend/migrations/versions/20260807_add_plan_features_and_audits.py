"""Alembic revision: add plan_features, plan_addons, plan_audit_logs and plan fields

NOTE: Set `down_revision` to the current head of your migrations if needed.
This file was generated to mirror backend/migrations/add_plan_features_and_audits.sql
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20260807_add_plan_features_and_audits'
down_revision = None  # <-- update this to your previous migration id if required
branch_labels = None
depends_on = None


def upgrade():
    # Add created_by and updated_at to plans table
    with op.batch_alter_table('plans') as batch_op:
        try:
            batch_op.add_column(sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True))
        except Exception:
            # column may already exist
            pass
        try:
            batch_op.add_column(sa.Column('updated_at', sa.DateTime(), nullable=True))
        except Exception:
            pass

    # Create plan_features table
    op.create_table(
        'plan_features',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column('plan_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('plans.id', ondelete='CASCADE'), nullable=False),
        sa.Column('key', sa.String(length=100), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('limit', sa.Integer(), nullable=True),
        sa.Column('unit', sa.String(length=50), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
    )
    op.create_index('idx_plan_features_plan_id', 'plan_features', ['plan_id'])
    op.create_index('idx_plan_features_key', 'plan_features', ['key'])

    # Create plan_addons table
    op.create_table(
        'plan_addons',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column('plan_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('plans.id', ondelete='CASCADE'), nullable=False),
        sa.Column('code', sa.String(length=100), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('price', sa.Numeric(10, 2), nullable=False, server_default='0'),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
    )
    op.create_index('idx_plan_addons_plan_id', 'plan_addons', ['plan_id'])
    op.create_index('idx_plan_addons_code', 'plan_addons', ['code'])

    # Create plan_audit_logs table
    op.create_table(
        'plan_audit_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column('plan_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('plans.id', ondelete='SET NULL'), nullable=True),
        sa.Column('actor_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('action', sa.String(length=255), nullable=False),
        sa.Column('detail', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
    )
    op.create_index('idx_plan_audit_logs_plan_id', 'plan_audit_logs', ['plan_id'])


def downgrade():
    # Drop indexes and tables (reverse order)
    try:
        op.drop_index('idx_plan_audit_logs_plan_id', table_name='plan_audit_logs')
    except Exception:
        pass
    try:
        op.drop_table('plan_audit_logs')
    except Exception:
        pass

    try:
        op.drop_index('idx_plan_addons_code', table_name='plan_addons')
    except Exception:
        pass
    try:
        op.drop_index('idx_plan_addons_plan_id', table_name='plan_addons')
    except Exception:
        pass
    try:
        op.drop_table('plan_addons')
    except Exception:
        pass

    try:
        op.drop_index('idx_plan_features_key', table_name='plan_features')
    except Exception:
        pass
    try:
        op.drop_index('idx_plan_features_plan_id', table_name='plan_features')
    except Exception:
        pass
    try:
        op.drop_table('plan_features')
    except Exception:
        pass

    # Remove added columns from plans
    with op.batch_alter_table('plans') as batch_op:
        try:
            batch_op.drop_column('updated_at')
        except Exception:
            pass
        try:
            batch_op.drop_column('created_by')
        except Exception:
            pass
