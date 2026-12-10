"""Начальная схема фитнес-клуба.

Независимые таблицы members, trainers и halls создаются первыми.
Затем workouts, последней — bookings. downgrade удаляет таблицы
в обратном порядке, чтобы внешние ключи не мешали откату.
"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "members",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("full_name", sa.String(length=200), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("phone", sa.String(length=32), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email", name="uq_members_email"),
    )
    op.create_table(
        "trainers",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("full_name", sa.String(length=200), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("specialization", sa.String(length=100), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email", name="uq_trainers_email"),
    )
    op.create_table(
        "halls",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("capacity", sa.Integer(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint("capacity > 0", name="ck_halls_capacity"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", name="uq_halls_name"),
    )
    op.create_table(
        "workouts",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("hall_id", sa.Integer(), nullable=False),
        sa.Column("trainer_id", sa.Integer(), nullable=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("duration_minutes", sa.Integer(), nullable=False),
        sa.Column("capacity", sa.Integer(), nullable=False),
        sa.Column(
            "status",
            sa.String(length=20),
            server_default="scheduled",
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('scheduled', 'cancelled', 'completed')",
            name="ck_workouts_status",
        ),
        sa.CheckConstraint(
            "duration_minutes > 0",
            name="ck_workouts_duration_minutes",
        ),
        sa.CheckConstraint("capacity > 0", name="ck_workouts_capacity"),
        sa.ForeignKeyConstraint(
            ["hall_id"],
            ["halls.id"],
            name="fk_workouts_hall_id",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["trainer_id"],
            ["trainers.id"],
            name="fk_workouts_trainer_id",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_workouts_hall_id", "workouts", ["hall_id"])
    op.create_index("ix_workouts_trainer_id", "workouts", ["trainer_id"])
    op.create_index("ix_workouts_status", "workouts", ["status"])
    op.create_table(
        "bookings",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("workout_id", sa.Integer(), nullable=False),
        sa.Column("member_id", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["member_id"],
            ["members.id"],
            name="fk_bookings_member_id",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["workout_id"],
            ["workouts.id"],
            name="fk_bookings_workout_id",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "workout_id",
            "member_id",
            name="uq_bookings_workout_member",
        ),
    )
    op.create_index("ix_bookings_member_id", "bookings", ["member_id"])
    op.create_index("ix_bookings_workout_id", "bookings", ["workout_id"])


def downgrade() -> None:
    op.drop_index("ix_bookings_workout_id", table_name="bookings")
    op.drop_index("ix_bookings_member_id", table_name="bookings")
    op.drop_table("bookings")
    op.drop_index("ix_workouts_status", table_name="workouts")
    op.drop_index("ix_workouts_trainer_id", table_name="workouts")
    op.drop_index("ix_workouts_hall_id", table_name="workouts")
    op.drop_table("workouts")
    op.drop_table("halls")
    op.drop_table("trainers")
    op.drop_table("members")
