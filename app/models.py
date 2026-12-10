from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Member(Base):
    """Клиент клуба. Удаление запрещено, пока есть записи на занятия."""

    __tablename__ = "members"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(254), unique=True, nullable=False)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    bookings: Mapped[list["Booking"]] = relationship(
        back_populates="member",
        passive_deletes=True,
    )


class Trainer(Base):
    """Тренер. При удалении занятия остаются, а ссылка на тренера обнуляется."""

    __tablename__ = "trainers"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(254), unique=True, nullable=False)
    specialization: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    workouts: Mapped[list["Workout"]] = relationship(
        back_populates="trainer",
        passive_deletes=True,
    )


class Hall(Base):
    """Зал. Удаление запрещено, пока в нём есть занятия."""

    __tablename__ = "halls"
    __table_args__ = (CheckConstraint("capacity > 0", name="ck_halls_capacity"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    workouts: Mapped[list["Workout"]] = relationship(
        back_populates="hall",
        passive_deletes=True,
    )


class Workout(Base):
    """Групповое занятие. Привязано к залу и, по желанию, к тренеру."""

    __tablename__ = "workouts"
    __table_args__ = (
        CheckConstraint(
            "status IN ('scheduled', 'cancelled', 'completed')",
            name="ck_workouts_status",
        ),
        CheckConstraint("duration_minutes > 0", name="ck_workouts_duration_minutes"),
        CheckConstraint("capacity > 0", name="ck_workouts_capacity"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    hall_id: Mapped[int] = mapped_column(
        ForeignKey("halls.id", ondelete="RESTRICT"),
        nullable=False,
    )
    trainer_id: Mapped[int | None] = mapped_column(
        ForeignKey("trainers.id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default="scheduled",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    hall: Mapped[Hall] = relationship(back_populates="workouts")
    trainer: Mapped[Trainer | None] = relationship(back_populates="workouts")
    bookings: Mapped[list["Booking"]] = relationship(
        back_populates="workout",
        passive_deletes=True,
    )


class Booking(Base):
    """Запись клиента на занятие. Один клиент не может записаться дважды."""

    __tablename__ = "bookings"
    __table_args__ = (
        UniqueConstraint(
            "workout_id",
            "member_id",
            name="uq_bookings_workout_member",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    workout_id: Mapped[int] = mapped_column(
        ForeignKey("workouts.id", ondelete="CASCADE"),
        nullable=False,
    )
    member_id: Mapped[int] = mapped_column(
        ForeignKey("members.id", ondelete="RESTRICT"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    workout: Mapped[Workout] = relationship(back_populates="bookings")
    member: Mapped[Member] = relationship(back_populates="bookings")
