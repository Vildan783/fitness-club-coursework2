from datetime import datetime
from typing import Annotated, ClassVar, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

Name = Annotated[str, Field(min_length=1, max_length=200)]
ShortName = Annotated[str, Field(min_length=1, max_length=100)]
Email = Annotated[str, Field(max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")]
Phone = Annotated[str, Field(min_length=5, max_length=32)]
Description = Annotated[str, Field(min_length=1, max_length=4000)]
PositiveInt = Annotated[int, Field(ge=1, le=500)]
DurationMinutes = Annotated[int, Field(ge=1, le=480)]
ResourceId = Annotated[int, Field(gt=0)]
WorkoutStatus = Literal["scheduled", "cancelled", "completed"]


class StrictUpdate(BaseModel):
    """PATCH-схема: явное null у обязательных полей отклоняется."""

    required_fields: ClassVar[tuple[str, ...]] = ()

    @model_validator(mode="after")
    def reject_null_for_required_fields(self) -> Self:
        for field in self.required_fields:
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} не может быть пустым")
        return self


class MemberCreate(BaseModel):
    full_name: Name
    email: Email
    phone: Phone | None = None


class MemberUpdate(StrictUpdate):
    required_fields = ("full_name", "email")

    full_name: Name | None = None
    email: Email | None = None
    phone: Phone | None = None


class MemberRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    phone: str | None
    created_at: datetime


class TrainerCreate(BaseModel):
    full_name: Name
    email: Email
    specialization: ShortName


class TrainerUpdate(StrictUpdate):
    required_fields = ("full_name", "email", "specialization")

    full_name: Name | None = None
    email: Email | None = None
    specialization: ShortName | None = None


class TrainerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    specialization: str
    created_at: datetime


class HallCreate(BaseModel):
    name: ShortName
    capacity: PositiveInt
    description: Description | None = None


class HallUpdate(StrictUpdate):
    required_fields = ("name", "capacity")

    name: ShortName | None = None
    capacity: PositiveInt | None = None
    description: Description | None = None


class HallRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    capacity: int
    description: str | None
    created_at: datetime


class WorkoutCreate(BaseModel):
    hall_id: ResourceId
    trainer_id: ResourceId | None = None
    title: Name
    description: Description | None = None
    starts_at: datetime
    duration_minutes: DurationMinutes
    capacity: PositiveInt
    status: WorkoutStatus = "scheduled"


class WorkoutUpdate(StrictUpdate):
    required_fields = (
        "hall_id",
        "title",
        "starts_at",
        "duration_minutes",
        "capacity",
        "status",
    )

    hall_id: ResourceId | None = None
    trainer_id: ResourceId | None = None
    title: Name | None = None
    description: Description | None = None
    starts_at: datetime | None = None
    duration_minutes: DurationMinutes | None = None
    capacity: PositiveInt | None = None
    status: WorkoutStatus | None = None


class WorkoutRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    hall_id: int
    trainer_id: int | None
    title: str
    description: str | None
    starts_at: datetime
    duration_minutes: int
    capacity: int
    status: WorkoutStatus
    created_at: datetime


class BookingCreate(BaseModel):
    workout_id: ResourceId
    member_id: ResourceId


class BookingUpdate(StrictUpdate):
    required_fields = ("workout_id", "member_id")

    workout_id: ResourceId | None = None
    member_id: ResourceId | None = None


class BookingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    workout_id: int
    member_id: int
    created_at: datetime
