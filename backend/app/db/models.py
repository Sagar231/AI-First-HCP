"""ORM models for the HCP CRM domain."""
from datetime import datetime

from sqlalchemy import JSON, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.db.session import Base


class HCP(Base):
    """Healthcare Professional."""

    __tablename__ = "hcps"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    specialty = Column(String(255), nullable=True)
    institution = Column(String(255), nullable=True)
    email = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Material(Base):
    """A piece of marketing material (brochure, PDF, sample, etc.)."""

    __tablename__ = "materials"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    kind = Column(String(50), nullable=False, default="brochure")  # brochure | pdf | sample
    product = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class Interaction(Base):
    """A logged interaction between a sales rep and one or more HCPs."""

    __tablename__ = "interactions"

    id = Column(Integer, primary_key=True, index=True)
    hcp_id = Column(Integer, ForeignKey("hcps.id"), nullable=True)
    hcp_name = Column(String(255), nullable=True)  # denormalized for prompt-driven logging
    interaction_type = Column(String(50), nullable=True)  # Meeting | Call | Email
    date = Column(String(20), nullable=True)
    time = Column(String(20), nullable=True)
    attendees = Column(JSON, default=list)
    topics_discussed = Column(Text, nullable=True)
    materials_shared = Column(JSON, default=list)
    samples_distributed = Column(JSON, default=list)
    sentiment = Column(String(20), nullable=True)  # Positive | Neutral | Negative
    outcomes = Column(Text, nullable=True)
    follow_up_actions = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    hcp = relationship("HCP", lazy="joined")
