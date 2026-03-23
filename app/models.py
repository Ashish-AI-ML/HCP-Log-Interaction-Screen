import uuid
from datetime import datetime
from sqlalchemy import Column, String, Date, Time, DateTime, Text, ARRAY
from sqlalchemy.dialects.postgresql import UUID
from app.database import Base


class Interaction(Base):
    __tablename__ = "interactions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    hcp_name = Column(String(255), nullable=True)
    date = Column(Date, nullable=True)
    time = Column(String(10), nullable=True)
    interaction_type = Column(String(50), nullable=True)  # Meeting | Call | Email | Conference
    attendees = Column(ARRAY(String), default=list)
    topics = Column(Text, nullable=True)
    materials = Column(ARRAY(String), default=list)
    samples = Column(ARRAY(String), default=list)
    sentiment = Column(String(20), nullable=True)  # Positive | Neutral | Negative
    outcomes = Column(Text, nullable=True)
    followups = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": str(self.id),
            "hcp_name": self.hcp_name,
            "date": self.date.isoformat() if self.date else None,
            "time": self.time,
            "interaction_type": self.interaction_type,
            "attendees": self.attendees or [],
            "topics": self.topics,
            "materials": self.materials or [],
            "samples": self.samples or [],
            "sentiment": self.sentiment,
            "outcomes": self.outcomes,
            "followups": self.followups,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
