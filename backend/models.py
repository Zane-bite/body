from sqlalchemy import Column, Integer, String, Text, Date, DateTime, Float, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base

class Person(Base):
    __tablename__ = "persons"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, index=True)
    name_en = Column(String(200))
    birth_date = Column(String(50))
    age = Column(Integer)
    birth_place = Column(String(200))
    gender = Column(String(10))
    nationality = Column(String(100))
    current_position = Column(String(300))
    party = Column(String(200))
    education = Column(Text)
    career_history = Column(Text)
    committee_seats = Column(Text)
    # Political
    ethnicity = Column(String(100))
    past_positions = Column(Text)
    constituency = Column(String(200))
    first_elected_year = Column(Integer)
    reelection_count = Column(Integer)
    incumbent_status = Column(String(20))
    term_start = Column(String(50))
    term_end = Column(String(50))
    chamber = Column(String(100))
    # Education structured
    education_institution = Column(String(300))
    education_degree = Column(String(100))
    education_major = Column(String(200))
    education_year = Column(String(50))
    # Career
    pre_political_career = Column(Text)
    organizations = Column(Text)
    # Social relations
    spouse = Column(String(200))
    children = Column(Text)
    allies = Column(Text)
    opponents = Column(Text)
    # Meta
    source_url = Column(Text)
    photo_url = Column(String(500))
    notes = Column(Text)
    tags = Column(Text)
    political_positioning = Column(String(50))
    core_issue_tags = Column(Text)
    governing_style = Column(String(50))
    background_tags = Column(Text)
    status = Column(String(20), default="draft")  # draft / confirmed
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

    opinions = relationship("Opinion", back_populates="person", cascade="all, delete-orphan")
    relationships_from = relationship("Relationship", foreign_keys="Relationship.person_id",
                                       back_populates="person", cascade="all, delete-orphan")

class Opinion(Base):
    __tablename__ = "opinions"

    id = Column(Integer, primary_key=True, index=True)
    person_id = Column(Integer, ForeignKey("persons.id"), nullable=False)
    material_id = Column(Integer, ForeignKey("opinion_materials.id"))
    topic_category_id = Column(Integer, ForeignKey("opinion_topic_categories.id"))
    topic_id = Column(Integer, ForeignKey("opinion_topics.id"))
    topic = Column(String(200), nullable=False)
    summary = Column(Text, nullable=False)
    key_quote = Column(Text)
    quote_candidates = Column(Text)
    source_url = Column(Text)
    source_platform = Column(String(200))
    source_published_at = Column(String(100))
    reviewer_notes = Column(Text)
    review_status = Column(String(30), default="ai_draft")  # ai_draft / source_verified / approved
    source_checked_at = Column(DateTime)
    approved_at = Column(DateTime)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

    person = relationship("Person", back_populates="opinions")
    material = relationship("OpinionMaterial", back_populates="opinions")
    topic_category = relationship("OpinionTopicCategory", back_populates="opinions")
    topic_ref = relationship("OpinionTopic", back_populates="opinions")


class OpinionMaterial(Base):
    __tablename__ = "opinion_materials"

    id = Column(Integer, primary_key=True, index=True)
    person_id = Column(Integer, ForeignKey("persons.id"), nullable=False)
    title = Column(String(200), nullable=False)
    material_type = Column(String(100), nullable=False)
    raw_text = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

    opinions = relationship("Opinion", back_populates="material")


class OpinionTopicCategory(Base):
    __tablename__ = "opinion_topic_categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, unique=True)
    is_custom = Column(Boolean, default=False)
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

    topics = relationship("OpinionTopic", back_populates="category", cascade="all, delete-orphan")
    opinions = relationship("Opinion", back_populates="topic_category")


class OpinionTopic(Base):
    __tablename__ = "opinion_topics"

    id = Column(Integer, primary_key=True, index=True)
    category_id = Column(Integer, ForeignKey("opinion_topic_categories.id"), nullable=False)
    name = Column(String(200), nullable=False)
    is_custom = Column(Boolean, default=False)
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

    category = relationship("OpinionTopicCategory", back_populates="topics")
    opinions = relationship("Opinion", back_populates="topic_ref")


class OpinionAuditLog(Base):
    __tablename__ = "opinion_audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    person_id = Column(Integer, ForeignKey("persons.id"), nullable=False)
    entity_type = Column(String(50), nullable=False)
    entity_id = Column(Integer, nullable=False)
    action = Column(String(100), nullable=False)
    detail = Column(Text)
    created_at = Column(DateTime, server_default=func.now())

class Relationship(Base):
    __tablename__ = "relationships"

    id = Column(Integer, primary_key=True, index=True)
    person_id = Column(Integer, ForeignKey("persons.id"), nullable=False)
    related_name = Column(String(200), nullable=False)
    target_person_id = Column(Integer, ForeignKey("persons.id"))
    target_type = Column(String(50), default="person")
    relation_type = Column(String(100))  # colleague, ally, opponent, family, donor
    confidence = Column(Float, default=0.5)
    description = Column(Text)
    source_url = Column(Text)
    review_status = Column(String(30), default="confirmed")
    reviewer_notes = Column(Text)
    reviewed_at = Column(DateTime)

    person = relationship("Person", foreign_keys=[person_id], back_populates="relationships_from")


class ReportTemplate(Base):
    __tablename__ = "report_templates"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, unique=True)
    report_type = Column(String(100), nullable=False)
    is_custom = Column(Boolean, default=False)
    section_config = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

    reports = relationship("GeneratedReport", back_populates="template")


class GeneratedReport(Base):
    __tablename__ = "generated_reports"

    id = Column(Integer, primary_key=True, index=True)
    person_id = Column(Integer, ForeignKey("persons.id"), nullable=False)
    template_id = Column(Integer, ForeignKey("report_templates.id"), nullable=False)
    title = Column(String(300), nullable=False)
    report_type = Column(String(100), nullable=False)
    status = Column(String(30), default="draft")  # draft / in_review / approved
    source_footnotes = Column(Text)
    network_snapshot_url = Column(Text)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

    template = relationship("ReportTemplate", back_populates="reports")
    sections = relationship("ReportSection", back_populates="report", cascade="all, delete-orphan")


class ReportSection(Base):
    __tablename__ = "report_sections"

    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(Integer, ForeignKey("generated_reports.id"), nullable=False)
    section_key = Column(String(100), nullable=False)
    section_title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    footnotes = Column(Text)
    reviewed = Column(Boolean, default=False)
    reviewer_notes = Column(Text)
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

    report = relationship("GeneratedReport", back_populates="sections")


class AISetting(Base):
    __tablename__ = "ai_settings"

    id = Column(Integer, primary_key=True, index=True)
    provider = Column(String(50), nullable=False, default="deepseek")
    model_name = Column(String(200), nullable=False)
    api_key = Column(Text, nullable=False)
    base_url = Column(Text)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), nullable=False, unique=True, index=True)
    password_hash = Column(Text, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())
