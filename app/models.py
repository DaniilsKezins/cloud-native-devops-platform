
from sqlalchemy import Boolean, Integer, String
from sqlalchemy.orm import mapped_column

from app.database import Base


class TaskModel(Base):
    __tablename__ = "tasks"

    id = mapped_column(Integer, primary_key=True, index=True)
    title = mapped_column(String(200), nullable=False)
    description = mapped_column(String, default="")
    completed = mapped_column(Boolean, default=False)
