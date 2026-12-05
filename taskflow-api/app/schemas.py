from datetime import datetime
from typing import Annotated, ClassVar, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

Name = Annotated[str, Field(min_length=1, max_length=200)]
Email = Annotated[str, Field(max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")]
LabelName = Annotated[str, Field(min_length=1, max_length=100)]
Color = Annotated[str, Field(pattern=r"^#[0-9A-Fa-f]{6}$")]
CommentBody = Annotated[str, Field(min_length=1)]
ResourceId = Annotated[int, Field(gt=0)]
TaskStatus = Literal["open", "in_progress", "done"]
TaskPriority = Literal["low", "medium", "high"]


class UpdatePayload(BaseModel):
    non_nullable_fields: ClassVar[tuple[str, ...]] = ()

    @model_validator(mode="after")
    def reject_nulls(self) -> Self:
        for field in self.non_nullable_fields:
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class Record(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class ProjectCreate(BaseModel):
    name: Name
    description: str | None = None


class ProjectUpdate(UpdatePayload):
    non_nullable_fields = ("name",)

    name: Name | None = None
    description: str | None = None


class ProjectRead(ProjectCreate, Record):
    pass


class UserCreate(BaseModel):
    name: Name
    email: Email


class UserUpdate(UpdatePayload):
    non_nullable_fields = ("name", "email")

    name: Name | None = None
    email: Email | None = None


class UserRead(UserCreate, Record):
    pass


class LabelCreate(BaseModel):
    name: LabelName
    color: Color | None = None


class LabelUpdate(UpdatePayload):
    non_nullable_fields = ("name",)

    name: LabelName | None = None
    color: Color | None = None


class LabelRead(LabelCreate, Record):
    pass


class TaskCreate(BaseModel):
    project_id: ResourceId
    title: Name
    description: str | None = None
    assignee_id: ResourceId | None = None
    label_id: ResourceId | None = None
    status: TaskStatus = "open"
    priority: TaskPriority = "medium"


class TaskUpdate(UpdatePayload):
    non_nullable_fields = ("project_id", "title", "status", "priority")

    project_id: ResourceId | None = None
    title: Name | None = None
    description: str | None = None
    assignee_id: ResourceId | None = None
    label_id: ResourceId | None = None
    status: TaskStatus | None = None
    priority: TaskPriority | None = None


class TaskRead(TaskCreate, Record):
    pass


class CommentCreate(BaseModel):
    task_id: ResourceId
    author_id: ResourceId
    body: CommentBody


class CommentUpdate(UpdatePayload):
    non_nullable_fields = ("task_id", "author_id", "body")

    task_id: ResourceId | None = None
    author_id: ResourceId | None = None
    body: CommentBody | None = None


class CommentRead(CommentCreate, Record):
    pass
