import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.database import Base


def _uuid():
    return str(uuid.uuid4())


def _now():
    return datetime.now(timezone.utc)


class Event(Base):
    __tablename__ = "events"

    id         = Column(String, primary_key=True, default=_uuid)
    name       = Column(String, nullable=False, unique=True)   # unique enforced at DB level
    total_seats = Column(Integer, nullable=False)
    event_date = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

    registrations = relationship("Registration", back_populates="event")

    @property
    def active_registrations(self):
        """Count only non-cancelled registrations."""
        return [r for r in self.registrations if not r.is_cancelled]

    @property
    def available_seats(self):
        """
        Always computed — never stored.
        Storing it as a column creates a second source of truth that
        can drift out of sync under concurrent writes.
        """
        return self.total_seats - len(self.active_registrations)


class Registration(Base):
    __tablename__ = "registrations"

    id            = Column(String, primary_key=True, default=_uuid)
    event_id      = Column(String, ForeignKey("events.id"), nullable=False)
    user_name     = Column(String, nullable=False)
    registered_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    is_cancelled  = Column(Boolean, default=False, nullable=False)
    cancelled_at  = Column(DateTime(timezone=True), nullable=True)

    event = relationship("Event", back_populates="registrations")
