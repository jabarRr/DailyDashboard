"""places events and sessions"""

import sqlalchemy as sa
from alembic import op

revision = '6df8005dd77c'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('login_failures',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_login_failures'))
    )
    op.create_index(op.f('ix_login_failures_at'), 'login_failures', ['at'], unique=False)
    op.create_table('places',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(), nullable=False),
    sa.Column('kind', sa.String(), nullable=False),
    sa.Column('travel_minutes', sa.Integer(), nullable=False),
    sa.Column('usable_minutes', sa.Integer(), nullable=False),
    sa.CheckConstraint("kind IN ('uni', 'work', 'other')", name=op.f('ck_places_kind')),
    sa.CheckConstraint('travel_minutes >= 0', name=op.f('ck_places_travel')),
    sa.CheckConstraint('usable_minutes BETWEEN 0 AND travel_minutes', name=op.f('ck_places_usable')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_places'))
    )
    op.create_index('uq_places_kind', 'places', ['kind'], unique=True, postgresql_where=sa.text("kind <> 'other'"))
    op.create_table('sessions',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('token_hash', sa.String(), nullable=False),
    sa.Column('device_name', sa.String(), nullable=False),
    sa.Column('last_seen_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_sessions')),
    sa.UniqueConstraint('token_hash', name=op.f('uq_sessions_token_hash'))
    )
    op.create_table('activity_rules',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('title', sa.String(), nullable=False),
    sa.Column('weekdays', sa.ARRAY(sa.SmallInteger()), nullable=False),
    sa.Column('start', sa.Time(), nullable=False),
    sa.Column('end', sa.Time(), nullable=False),
    sa.Column('starts_on', sa.Date(), nullable=False),
    sa.Column('ends_on', sa.Date(), nullable=True),
    sa.Column('skipped', sa.ARRAY(sa.Date()), nullable=False),
    sa.Column('place_id', sa.Integer(), nullable=True),
    sa.Column('travel_minutes', sa.Integer(), nullable=True),
    sa.ForeignKeyConstraint(['place_id'], ['places.id'], name=op.f('fk_activity_rules_place_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_activity_rules'))
    )
    op.create_table('events',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('source', sa.String(), nullable=False),
    sa.Column('title', sa.String(), nullable=False),
    sa.Column('starts_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('ends_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('place_id', sa.Integer(), nullable=True),
    sa.Column('travel_minutes', sa.Integer(), nullable=True),
    sa.CheckConstraint("source IN ('uni', 'work', 'activity')", name=op.f('ck_events_source')),
    sa.CheckConstraint('ends_at > starts_at', name=op.f('ck_events_order')),
    sa.ForeignKeyConstraint(['place_id'], ['places.id'], name=op.f('fk_events_place_id')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_events'))
    )
    op.create_index(op.f('ix_events_starts_at'), 'events', ['starts_at'], unique=False)
    op.create_index('uq_events_work_start', 'events', ['starts_at'], unique=True, postgresql_where=sa.text("source = 'work'"))
    op.execute(
        "INSERT INTO places (name, kind, travel_minutes, usable_minutes) "
        "VALUES ('Uni', 'uni', 105, 0), ('Work', 'work', 60, 0)"
    )


def downgrade() -> None:
    op.drop_index('uq_events_work_start', table_name='events', postgresql_where=sa.text("source = 'work'"))
    op.drop_index(op.f('ix_events_starts_at'), table_name='events')
    op.drop_table('events')
    op.drop_table('activity_rules')
    op.drop_table('sessions')
    op.drop_index('uq_places_kind', table_name='places', postgresql_where=sa.text("kind <> 'other'"))
    op.drop_table('places')
    op.drop_index(op.f('ix_login_failures_at'), table_name='login_failures')
    op.drop_table('login_failures')
