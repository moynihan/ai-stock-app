"""initial schema

Revision ID: 4596cfe05153
Revises:
Create Date: 2026-03-22 23:19:05.640292

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '4596cfe05153'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('recommendations',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('ticker', sa.String(length=10), nullable=False),
        sa.Column('risk_level', sa.Enum('LOW', 'MEDIUM', 'HIGH', 'MEME', name='risklevel'), nullable=False),
        sa.Column('reasoning', sa.Text(), nullable=False),
        sa.Column('gain_range_min', sa.Float(), nullable=False),
        sa.Column('gain_range_max', sa.Float(), nullable=False),
        sa.Column('confidence', sa.Integer(), nullable=False),
        sa.Column('data_sources', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_recommendations_date', 'recommendations', ['date'])
    op.create_index('ix_recommendations_ticker', 'recommendations', ['ticker'])

    op.create_table('real_portfolio',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('ticker', sa.String(length=10), nullable=False),
        sa.Column('amount_invested', sa.Float(), nullable=False),
        sa.Column('entry_price', sa.Float(), nullable=False),
        sa.Column('shares', sa.Float(), nullable=False),
        sa.Column('entry_date', sa.Date(), nullable=False),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_real_portfolio_ticker', 'real_portfolio', ['ticker'])

    op.create_table('paper_portfolio',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('ticker', sa.String(length=10), nullable=False),
        sa.Column('entry_date', sa.Date(), nullable=False),
        sa.Column('entry_price', sa.Float(), nullable=False),
        sa.Column('shares', sa.Float(), nullable=False),
        sa.Column('status', sa.Enum('OPEN', 'CLOSED', name='positionstatus'), nullable=False),
        sa.Column('close_date', sa.Date(), nullable=True),
        sa.Column('close_price', sa.Float(), nullable=True),
        sa.Column('recommendation_id', sa.String(), nullable=True),
        sa.ForeignKeyConstraint(['recommendation_id'], ['recommendations.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_paper_portfolio_ticker', 'paper_portfolio', ['ticker'])

    op.create_table('sell_signals',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('ticker', sa.String(length=10), nullable=False),
        sa.Column('portfolio_type', sa.Enum('paper', 'real', name='portfoliotype'), nullable=False),
        sa.Column('position_id', sa.String(), nullable=False),
        sa.Column('signal', sa.Enum('HOLD', 'SELL', 'BUY_MORE', name='signaltype'), nullable=False),
        sa.Column('reasoning', sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_sell_signals_date', 'sell_signals', ['date'])
    op.create_index('ix_sell_signals_ticker', 'sell_signals', ['ticker'])

    op.create_table('portfolio_snapshots',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('portfolio_type', sa.Enum('paper', 'real', name='portfoliotype', create_constraint=False), nullable=False),
        sa.Column('ticker', sa.String(length=10), nullable=False),
        sa.Column('current_price', sa.Float(), nullable=False),
        sa.Column('gain_loss_dollars', sa.Float(), nullable=False),
        sa.Column('gain_loss_pct', sa.Float(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_portfolio_snapshots_date', 'portfolio_snapshots', ['date'])

    op.create_table('app_settings',
        sa.Column('key', sa.String(), nullable=False),
        sa.Column('value', sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint('key')
    )


def downgrade() -> None:
    op.drop_table('app_settings')
    op.drop_table('portfolio_snapshots')
    op.drop_table('sell_signals')
    op.drop_table('paper_portfolio')
    op.drop_table('real_portfolio')
    op.drop_table('recommendations')
    op.execute("DROP TYPE IF EXISTS risklevel")
    op.execute("DROP TYPE IF EXISTS positionstatus")
    op.execute("DROP TYPE IF EXISTS portfoliotype")
    op.execute("DROP TYPE IF EXISTS signaltype")
