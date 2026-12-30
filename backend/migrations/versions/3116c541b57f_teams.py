"""teams

Revision ID: 3116c541b57f
Revises: 48260338b254
Create Date: 2026-12-30 11:44:46.406136

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel


# revision identifiers, used by Alembic.
revision: str = '3116c541b57f'
down_revision: Union[str, Sequence[str], None] = '48260338b254'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _add_team_id(table: str) -> None:
    """Rows from before there were teams go to the default team."""
    op.add_column(table, sa.Column('team_id', sa.Integer(), nullable=True))
    op.execute(f"UPDATE {table} SET team_id = (SELECT id FROM teams WHERE name = 'Default team')")
    op.alter_column(table, 'team_id', nullable=False)


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('teams',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('code_hash', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('intake_key_hash', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('code_hash'),
    sa.UniqueConstraint('intake_key_hash'),
    sa.UniqueConstraint('name')
    )
    # The code and key are set by "python -m scripts.add_team --default"; until then nothing matches
    op.execute("""
        INSERT INTO teams (name, code_hash, intake_key_hash)
        SELECT 'Default team', 'not set', 'not set'
        WHERE EXISTS (SELECT 1 FROM users) OR EXISTS (SELECT 1 FROM tasks)
    """)
    _add_team_id('emails')
    op.drop_constraint(op.f('emails_external_id_key'), 'emails', type_='unique')
    op.drop_index(op.f('ix_emails_reply_to'), table_name='emails')
    op.create_index('ix_emails_team_reply_to', 'emails', ['team_id', 'reply_to'], unique=False)
    op.create_unique_constraint('uq_emails_team_external_id', 'emails', ['team_id', 'external_id'])
    op.create_foreign_key('fk_emails_team', 'emails', 'teams', ['team_id'], ['id'])
    _add_team_id('tasks')
    op.drop_index(op.f('ix_tasks_new_reply'), table_name='tasks', postgresql_where='((merged_into_id IS NULL) AND has_new_reply)')
    op.create_index('ix_tasks_new_reply', 'tasks', ['team_id', sa.literal_column('last_email_at DESC'), sa.literal_column('id DESC')], unique=False, postgresql_where=sa.text('merged_into_id IS NULL AND has_new_reply'))
    op.drop_index(op.f('ix_tasks_recent'), table_name='tasks', postgresql_where='(merged_into_id IS NULL)')
    op.create_index('ix_tasks_recent', 'tasks', ['team_id', sa.literal_column('last_email_at DESC'), sa.literal_column('id DESC')], unique=False, postgresql_where=sa.text('merged_into_id IS NULL'))
    op.drop_index(op.f('ix_tasks_status_recent'), table_name='tasks', postgresql_where='(merged_into_id IS NULL)')
    op.create_index('ix_tasks_status_recent', 'tasks', ['team_id', 'status', sa.literal_column('last_email_at DESC'), sa.literal_column('id DESC')], unique=False, postgresql_where=sa.text('merged_into_id IS NULL'))
    op.create_foreign_key('fk_tasks_team', 'tasks', 'teams', ['team_id'], ['id'])
    _add_team_id('users')
    op.create_index(op.f('ix_users_team_id'), 'users', ['team_id'], unique=False)
    op.create_foreign_key('fk_users_team', 'users', 'teams', ['team_id'], ['id'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('fk_users_team', 'users', type_='foreignkey')
    op.drop_index(op.f('ix_users_team_id'), table_name='users')
    op.drop_column('users', 'team_id')
    op.drop_constraint('fk_tasks_team', 'tasks', type_='foreignkey')
    op.drop_index('ix_tasks_status_recent', table_name='tasks', postgresql_where=sa.text('merged_into_id IS NULL'))
    op.create_index(op.f('ix_tasks_status_recent'), 'tasks', ['status', sa.literal_column('last_email_at DESC'), sa.literal_column('id DESC')], unique=False, postgresql_where='(merged_into_id IS NULL)')
    op.drop_index('ix_tasks_recent', table_name='tasks', postgresql_where=sa.text('merged_into_id IS NULL'))
    op.create_index(op.f('ix_tasks_recent'), 'tasks', [sa.literal_column('last_email_at DESC'), sa.literal_column('id DESC')], unique=False, postgresql_where='(merged_into_id IS NULL)')
    op.drop_index('ix_tasks_new_reply', table_name='tasks', postgresql_where=sa.text('merged_into_id IS NULL AND has_new_reply'))
    op.create_index(op.f('ix_tasks_new_reply'), 'tasks', [sa.literal_column('last_email_at DESC'), sa.literal_column('id DESC')], unique=False, postgresql_where='((merged_into_id IS NULL) AND has_new_reply)')
    op.drop_column('tasks', 'team_id')
    op.drop_constraint('fk_emails_team', 'emails', type_='foreignkey')
    op.drop_constraint('uq_emails_team_external_id', 'emails', type_='unique')
    op.drop_index('ix_emails_team_reply_to', table_name='emails')
    op.create_index(op.f('ix_emails_reply_to'), 'emails', ['reply_to'], unique=False)
    op.create_unique_constraint(op.f('emails_external_id_key'), 'emails', ['external_id'], postgresql_nulls_not_distinct=False)
    op.drop_column('emails', 'team_id')
    op.drop_table('teams')
