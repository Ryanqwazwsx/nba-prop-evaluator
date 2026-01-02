"""Initial schema

Revision ID: 001_initial
Revises: 
Create Date: 2025-01-01 20:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001_initial'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create player_game_logs table
    op.create_table(
        'player_game_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('player_id', sa.String(), nullable=False),
        sa.Column('player_name', sa.String(), nullable=False),
        sa.Column('season', sa.String(), nullable=False, server_default='2025-26'),
        sa.Column('game_date', sa.DateTime(), nullable=False),
        sa.Column('pts', sa.Float(), nullable=True, server_default='0.0'),
        sa.Column('reb', sa.Float(), nullable=True, server_default='0.0'),
        sa.Column('ast', sa.Float(), nullable=True, server_default='0.0'),
        sa.Column('fg3m', sa.Float(), nullable=True, server_default='0.0'),
        sa.Column('stl', sa.Float(), nullable=True, server_default='0.0'),
        sa.Column('blk', sa.Float(), nullable=True, server_default='0.0'),
        sa.Column('tov', sa.Float(), nullable=True, server_default='0.0'),
        sa.Column('fga', sa.Float(), nullable=True, server_default='0.0'),
        sa.Column('fta', sa.Float(), nullable=True, server_default='0.0'),
        sa.Column('game_id', sa.String(), nullable=True),
        sa.Column('matchup', sa.String(), nullable=True),
        sa.Column('win_loss', sa.String(), nullable=True),
        sa.Column('minutes', sa.Float(), nullable=True),
        sa.Column('raw_data', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=True, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_player_game_logs_id', 'player_game_logs', ['id'], unique=False)
    op.create_index('ix_player_game_logs_player_id', 'player_game_logs', ['player_id'], unique=False)
    op.create_index('ix_player_game_logs_player_name', 'player_game_logs', ['player_name'], unique=False)
    op.create_index('ix_player_game_logs_game_id', 'player_game_logs', ['game_id'], unique=False)
    op.create_index('ix_player_game_logs_game_date', 'player_game_logs', ['game_date'], unique=False)
    op.create_index('idx_player_season_date', 'player_game_logs', ['player_id', 'season', 'game_date'], unique=False)
    op.create_index('idx_player_season', 'player_game_logs', ['player_id', 'season'], unique=False)

    # Create props table
    op.create_table(
        'props',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('prop_id', sa.String(), nullable=False),
        sa.Column('player_id', sa.String(), nullable=False),
        sa.Column('player_name', sa.String(), nullable=False),
        sa.Column('stat_type', sa.String(), nullable=False),
        sa.Column('line', sa.Float(), nullable=False),
        sa.Column('team', sa.String(), nullable=True),
        sa.Column('opponent', sa.String(), nullable=True),
        sa.Column('game_time', sa.DateTime(), nullable=True),
        sa.Column('direction_options', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('payout_type', sa.String(), nullable=True),
        sa.Column('raw_board_source', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=True, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('prop_id')
    )
    op.create_index('ix_props_id', 'props', ['id'], unique=False)
    op.create_index('ix_props_prop_id', 'props', ['prop_id'], unique=True)
    op.create_index('ix_props_player_id', 'props', ['player_id'], unique=False)
    op.create_index('ix_props_player_name', 'props', ['player_name'], unique=False)
    op.create_index('ix_props_stat_type', 'props', ['stat_type'], unique=False)
    op.create_index('ix_props_game_time', 'props', ['game_time'], unique=False)
    op.create_index('ix_props_created_at', 'props', ['created_at'], unique=False)
    op.create_index('idx_player_stat_line', 'props', ['player_id', 'stat_type', 'line'], unique=False)

    # Create computed_probabilities table
    op.create_table(
        'computed_probabilities',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('prop_key', sa.String(), nullable=False),
        sa.Column('player_id', sa.String(), nullable=False),
        sa.Column('player_name', sa.String(), nullable=False),
        sa.Column('stat_type', sa.String(), nullable=False),
        sa.Column('line', sa.Float(), nullable=False),
        sa.Column('probabilities', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('ev', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('projections', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('rationale', sa.Text(), nullable=True),
        sa.Column('model_confidence', sa.Float(), nullable=True),
        sa.Column('distribution_type', sa.String(), nullable=True),
        sa.Column('recommendation_tier', sa.String(), nullable=True),
        sa.Column('context_factors', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('data_source', sa.String(), nullable=True),
        sa.Column('num_games', sa.Integer(), nullable=True),
        sa.Column('computed_at', sa.DateTime(), nullable=True, server_default=sa.text('now()')),
        sa.Column('expires_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('prop_key')
    )
    op.create_index('ix_computed_probabilities_id', 'computed_probabilities', ['id'], unique=False)
    op.create_index('ix_computed_probabilities_prop_key', 'computed_probabilities', ['prop_key'], unique=True)
    op.create_index('ix_computed_probabilities_player_id', 'computed_probabilities', ['player_id'], unique=False)
    op.create_index('ix_computed_probabilities_player_name', 'computed_probabilities', ['player_name'], unique=False)
    op.create_index('ix_computed_probabilities_stat_type', 'computed_probabilities', ['stat_type'], unique=False)
    op.create_index('ix_computed_probabilities_computed_at', 'computed_probabilities', ['computed_at'], unique=False)
    op.create_index('ix_computed_probabilities_expires_at', 'computed_probabilities', ['expires_at'], unique=False)
    op.create_index('idx_prop_key', 'computed_probabilities', ['prop_key'], unique=False)
    op.create_index('idx_expires_at', 'computed_probabilities', ['expires_at'], unique=False)


def downgrade() -> None:
    op.drop_index('idx_expires_at', table_name='computed_probabilities')
    op.drop_index('idx_prop_key', table_name='computed_probabilities')
    op.drop_index('ix_computed_probabilities_expires_at', table_name='computed_probabilities')
    op.drop_index('ix_computed_probabilities_computed_at', table_name='computed_probabilities')
    op.drop_index('ix_computed_probabilities_stat_type', table_name='computed_probabilities')
    op.drop_index('ix_computed_probabilities_player_name', table_name='computed_probabilities')
    op.drop_index('ix_computed_probabilities_player_id', table_name='computed_probabilities')
    op.drop_index('ix_computed_probabilities_prop_key', table_name='computed_probabilities')
    op.drop_index('ix_computed_probabilities_id', table_name='computed_probabilities')
    op.drop_table('computed_probabilities')
    
    op.drop_index('idx_player_stat_line', table_name='props')
    op.drop_index('ix_props_created_at', table_name='props')
    op.drop_index('ix_props_game_time', table_name='props')
    op.drop_index('ix_props_stat_type', table_name='props')
    op.drop_index('ix_props_player_name', table_name='props')
    op.drop_index('ix_props_player_id', table_name='props')
    op.drop_index('ix_props_prop_id', table_name='props')
    op.drop_index('ix_props_id', table_name='props')
    op.drop_table('props')
    
    op.drop_index('idx_player_season', table_name='player_game_logs')
    op.drop_index('idx_player_season_date', table_name='player_game_logs')
    op.drop_index('ix_player_game_logs_game_date', table_name='player_game_logs')
    op.drop_index('ix_player_game_logs_game_id', table_name='player_game_logs')
    op.drop_index('ix_player_game_logs_player_name', table_name='player_game_logs')
    op.drop_index('ix_player_game_logs_player_id', table_name='player_game_logs')
    op.drop_index('ix_player_game_logs_id', table_name='player_game_logs')
    op.drop_table('player_game_logs')

