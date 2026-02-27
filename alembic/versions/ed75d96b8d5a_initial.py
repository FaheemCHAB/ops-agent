"""initial

Revision ID: ed75d96b8d5a
Revises: 0cd687f47b55
Create Date: 2026-01-27 11:54:59.984876

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'ed75d96b8d5a'
down_revision: Union[str, Sequence[str], None] = '0cd687f47b55'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Create the enum type if it doesn't exist
    invoice_status_enum = postgresql.ENUM('PENDING', 'GENERATED', 'ACCEPTED', 'DECLINED', 
                                          name='invoicestatus', create_type=False)
    invoice_status_enum.create(op.get_bind(), checkfirst=True)
    
    # Add column as nullable first
    op.add_column('invoices', 
                  sa.Column('status', 
                           sa.Enum('PENDING', 'GENERATED', 'ACCEPTED', 'DECLINED', 
                                  name='invoicestatus'),
                           nullable=True))
    
    # Set default value for existing rows
    op.execute("UPDATE invoices SET status = 'GENERATED' WHERE status IS NULL")
    
    # Now make it non-nullable
    op.alter_column('invoices', 'status', nullable=False)


def downgrade() -> None:
    """Downgrade schema."""
    # Drop the column
    op.drop_column('invoices', 'status')
    
    # Drop the enum type
    op.execute('DROP TYPE IF EXISTS invoicestatus')