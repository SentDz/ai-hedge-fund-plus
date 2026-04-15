"""add_custom_model_tables

Revision ID: 9c4a11f0d7b6
Revises: d5e78f9a1b2c
Create Date: 2026-04-14 21:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9c4a11f0d7b6'
down_revision: Union[str, None] = 'd5e78f9a1b2c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'custom_model_endpoints',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('name', sa.String(length=200), nullable=False),
        sa.Column('provider_label', sa.String(length=100), nullable=False),
        sa.Column('base_url', sa.String(length=500), nullable=False),
        sa.Column('api_key', sa.Text(), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('headers', sa.JSON(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_custom_model_endpoints_id'), 'custom_model_endpoints', ['id'], unique=False)

    op.create_table(
        'custom_models',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('endpoint_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('display_name', sa.String(length=200), nullable=False),
        sa.Column('model_name', sa.String(length=200), nullable=False),
        sa.Column('supports_json_mode', sa.Boolean(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.ForeignKeyConstraint(['endpoint_id'], ['custom_model_endpoints.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('endpoint_id', 'model_name', name='uq_custom_models_endpoint_model_name'),
    )
    op.create_index(op.f('ix_custom_models_id'), 'custom_models', ['id'], unique=False)
    op.create_index(op.f('ix_custom_models_endpoint_id'), 'custom_models', ['endpoint_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_custom_models_endpoint_id'), table_name='custom_models')
    op.drop_index(op.f('ix_custom_models_id'), table_name='custom_models')
    op.drop_table('custom_models')
    op.drop_index(op.f('ix_custom_model_endpoints_id'), table_name='custom_model_endpoints')
    op.drop_table('custom_model_endpoints')
