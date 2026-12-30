"""delivery details and addresses

Revision ID: 1d4bad14257a
Revises: 864350e87e6f
Create Date: 2026-12-30 05:38:15.170726

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1d4bad14257a'
down_revision: Union[str, Sequence[str], None] = '864350e87e6f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('addresses',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('label', sa.String(length=20), nullable=False),
    sa.Column('address', sa.String(length=500), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id', 'label')
    )
    op.create_index(op.f('ix_addresses_user_id'), 'addresses', ['user_id'], unique=False)
    op.add_column('menu_items', sa.Column('section', sa.String(length=30), server_default='Main course', nullable=False))
    op.add_column('orders', sa.Column('customer_phone', sa.String(length=10), server_default='', nullable=False))
    op.add_column('orders', sa.Column('instructions', sa.String(length=200), server_default='', nullable=False))
    op.add_column('orders', sa.Column('prep_minutes', sa.Integer(), nullable=True))
    op.add_column('orders', sa.Column('driver_stars', sa.Integer(), nullable=True))
    op.add_column('users', sa.Column('is_online', sa.Boolean(), server_default='true', nullable=False))


    # The one address customers had saved becomes their "Home".
    op.execute(
        "INSERT INTO addresses (user_id, label, address) SELECT id, 'Home', address FROM users WHERE address <> ''"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('users', 'is_online')
    op.drop_column('orders', 'driver_stars')
    op.drop_column('orders', 'prep_minutes')
    op.drop_column('orders', 'instructions')
    op.drop_column('orders', 'customer_phone')
    op.drop_column('menu_items', 'section')
    op.drop_index(op.f('ix_addresses_user_id'), table_name='addresses')
    op.drop_table('addresses')
