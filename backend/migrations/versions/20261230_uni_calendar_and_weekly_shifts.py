"""uni calendar and weekly shifts"""

import sqlalchemy as sa
from alembic import op

revision = 'a7e592d220ea'
down_revision = '6df8005dd77c'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('calendar_feed',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('url_encrypted', sa.String(), nullable=False),
    sa.Column('last_synced_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('last_error', sa.String(), nullable=True),
    sa.Column('last_added', sa.Integer(), nullable=False),
    sa.Column('last_changed', sa.Integer(), nullable=False),
    sa.Column('last_removed', sa.Integer(), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_calendar_feed'))
    )
    op.add_column('activity_rules', sa.Column('kind', sa.String(), server_default='activity', nullable=False))
    op.add_column('events', sa.Column('location', sa.String(), nullable=True))
    op.add_column('events', sa.Column('feed_uid', sa.String(), nullable=True))
    op.add_column('events', sa.Column('feed_occurrence', sa.String(), nullable=True))
    op.create_index('uq_events_feed', 'events', ['feed_uid', 'feed_occurrence'], unique=True)
    op.create_check_constraint(
        op.f('ck_activity_rules_kind'), 'activity_rules', "kind IN ('work', 'activity')"
    )


def downgrade() -> None:
    op.drop_index('uq_events_feed', table_name='events')
    op.drop_column('events', 'feed_occurrence')
    op.drop_column('events', 'feed_uid')
    op.drop_column('events', 'location')
    op.drop_column('activity_rules', 'kind')
    op.drop_table('calendar_feed')
