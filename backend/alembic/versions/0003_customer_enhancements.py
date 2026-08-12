"""customer enhancements

Revision ID: 0003_customer_enhancements
Revises: 0002_refresh_tokens
Create Date: 2026-08-05 16:56:00.000000
"""
from alembic import op
import sqlalchemy as sa
import sqlalchemy.dialects.postgresql as psql

# revision identifiers, used by Alembic.
revision = '0003_customer_enhancements'
down_revision = '0002_refresh_tokens'
branch_labels = None
depends_on = None


def upgrade():
    # add columns to customers
    op.add_column('customers', sa.Column('shipping_address', sa.Text(), nullable=True))
    op.add_column('customers', sa.Column('tax_id', sa.String(length=100), nullable=True))
    op.add_column('customers', sa.Column('company_type', sa.String(length=100), nullable=True))
    op.add_column('customers', sa.Column('status', sa.String(length=50), server_default='active', nullable=False))
    op.add_column('customers', sa.Column('archived', sa.Boolean(), server_default=sa.text('false'), nullable=False))

    # tags table
    op.create_table(
        'tags',
        sa.Column('id', psql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('name', sa.String(length=100), nullable=False, unique=True),
        sa.Column('description', sa.String(length=255)),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()')),
    )

    # association table for customer tags
    op.create_table(
        'customer_tag_rel',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('customer_id', psql.UUID(as_uuid=True), sa.ForeignKey('customers.id', ondelete='CASCADE'), nullable=False),
        sa.Column('tag_id', psql.UUID(as_uuid=True), sa.ForeignKey('tags.id', ondelete='CASCADE'), nullable=False),
    )

    # customer notes
    op.create_table(
        'customer_notes',
        sa.Column('id', psql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('customer_id', psql.UUID(as_uuid=True), sa.ForeignKey('customers.id', ondelete='CASCADE'), nullable=False),
        sa.Column('author_id', psql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()')),
    )

    # customer documents
    op.create_table(
        'customer_documents',
        sa.Column('id', psql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('customer_id', psql.UUID(as_uuid=True), sa.ForeignKey('customers.id', ondelete='CASCADE'), nullable=False),
        sa.Column('filename', sa.String(length=255), nullable=False),
        sa.Column('path', sa.String(length=1024), nullable=False),
        sa.Column('mimetype', sa.String(length=100)),
        sa.Column('size', sa.Integer()),
        sa.Column('uploaded_by', psql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('uploaded_at', sa.DateTime(), server_default=sa.text('now()')),
    )

    # activity timeline
    op.create_table(
        'activity_timeline',
        sa.Column('id', psql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('customer_id', psql.UUID(as_uuid=True), sa.ForeignKey('customers.id', ondelete='CASCADE'), nullable=False),
        sa.Column('actor_id', psql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('type', sa.String(length=100)),
        sa.Column('payload', sa.Text()),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()')),
    )


def downgrade():
    op.drop_table('activity_timeline')
    op.drop_table('customer_documents')
    op.drop_table('customer_notes')
    op.drop_table('customer_tag_rel')
    op.drop_table('tags')
    op.drop_column('customers', 'archived')
    op.drop_column('customers', 'status')
    op.drop_column('customers', 'company_type')
    op.drop_column('customers', 'tax_id')
    op.drop_column('customers', 'shipping_address')
