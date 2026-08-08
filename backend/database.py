import json
import os
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./persons.db")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL[len("postgres://"):]
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL[len("postgresql://"):]

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    from models import (
        Person, Opinion, Relationship, OpinionMaterial, OpinionTopicCategory, OpinionTopic, OpinionAuditLog,
        ReportTemplate, GeneratedReport, ReportSection, AISetting, User
    )
    Base.metadata.create_all(bind=engine)
    _migrate_persons_columns()
    _migrate_opinions_columns()
    _migrate_relationships_columns()
    seed_opinion_topics()
    seed_report_templates()

def _migrate_persons_columns():
    """Safely add new columns to persons table without losing existing data."""
    new_cols = [
        ("age", "INTEGER"),
        ("ethnicity", "VARCHAR(100)"),
        ("past_positions", "TEXT"),
        ("constituency", "VARCHAR(200)"),
        ("first_elected_year", "INTEGER"),
        ("reelection_count", "INTEGER"),
        ("incumbent_status", "VARCHAR(20)"),
        ("term_start", "VARCHAR(50)"),
        ("term_end", "VARCHAR(50)"),
        ("chamber", "VARCHAR(100)"),
        ("education_institution", "VARCHAR(300)"),
        ("education_degree", "VARCHAR(100)"),
        ("education_major", "VARCHAR(200)"),
        ("education_year", "VARCHAR(50)"),
        ("pre_political_career", "TEXT"),
        ("organizations", "TEXT"),
        ("spouse", "VARCHAR(200)"),
        ("children", "TEXT"),
        ("allies", "TEXT"),
        ("opponents", "TEXT"),
        ("political_positioning", "VARCHAR(50)"),
        ("core_issue_tags", "TEXT"),
        ("governing_style", "VARCHAR(50)"),
        ("background_tags", "TEXT"),
    ]
    _add_missing_columns("persons", new_cols)


def _migrate_opinions_columns():
    new_cols = [
        ("material_id", "INTEGER"),
        ("topic_category_id", "INTEGER"),
        ("topic_id", "INTEGER"),
        ("key_quote", "TEXT"),
        ("quote_candidates", "TEXT"),
        ("source_platform", "VARCHAR(200)"),
        ("source_published_at", "VARCHAR(100)"),
        ("reviewer_notes", "TEXT"),
        ("source_checked_at", "DATETIME"),
        ("approved_at", "DATETIME"),
    ]
    _add_missing_columns("opinions", new_cols)


def _migrate_relationships_columns():
    new_cols = [
        ("target_person_id", "INTEGER"),
        ("target_type", "VARCHAR(50) DEFAULT 'person'"),
        ("confidence", "FLOAT DEFAULT 0.5"),
        ("review_status", "VARCHAR(30) DEFAULT 'confirmed'"),
        ("reviewer_notes", "TEXT"),
        ("reviewed_at", "DATETIME"),
    ]
    _add_missing_columns("relationships", new_cols)


def _add_missing_columns(table_name: str, columns: list[tuple[str, str]]) -> None:
    """Add legacy columns using SQL that works with SQLite and PostgreSQL."""
    existing = {column["name"] for column in inspect(engine).get_columns(table_name)}
    preparer = engine.dialect.identifier_preparer
    quoted_table = preparer.quote(table_name)

    with engine.begin() as conn:
        for column_name, column_type in columns:
            if column_name in existing:
                continue
            if engine.dialect.name == "postgresql":
                column_type = column_type.replace("DATETIME", "TIMESTAMP")
            quoted_column = preparer.quote(column_name)
            conn.execute(text(
                f"ALTER TABLE {quoted_table} ADD COLUMN {quoted_column} {column_type}"
            ))


def seed_opinion_topics():
    from models import OpinionTopicCategory, OpinionTopic

    topic_map = {
        "经济与财政类": ["税收政策", "财政预算", "债务", "贸易"],
        "社会议题类": ["医疗", "教育", "移民", "枪支管制", "堕胎"],
        "外交与安全类": ["国防预算", "盟友关系", "特定地区政策"],
        "环境与能源类": ["气候变化", "新能源政策", "碳排放"],
        "自定义议题类": [],
    }
    db = SessionLocal()
    try:
        for category_order, (category_name, topics) in enumerate(topic_map.items(), start=1):
            category = db.query(OpinionTopicCategory).filter(OpinionTopicCategory.name == category_name).first()
            if not category:
                category = OpinionTopicCategory(
                    name=category_name,
                    is_custom=(category_name == "自定义议题类"),
                    sort_order=category_order,
                )
                db.add(category)
                db.flush()
            for topic_order, topic_name in enumerate(topics, start=1):
                existing_topic = db.query(OpinionTopic).filter(
                    OpinionTopic.category_id == category.id,
                    OpinionTopic.name == topic_name
                ).first()
                if not existing_topic:
                    db.add(OpinionTopic(
                        category_id=category.id,
                        name=topic_name,
                        is_custom=False,
                        sort_order=topic_order,
                    ))
        db.commit()
    finally:
        db.close()


def seed_report_templates():
    from models import ReportTemplate
    template_map = {
        "标准人物档案": {
            "report_type": "standard_profile",
            "sections": [
                {"key": "basic_info", "title": "基本信息"},
                {"key": "political_career", "title": "从政履历"},
                {"key": "education", "title": "教育背景"},
                {"key": "policy_positions", "title": "政策主张"},
                {"key": "network", "title": "关系网络"},
                {"key": "editorial_notes", "title": "编辑评注"},
            ],
        },
        "竞选分析报告": {
            "report_type": "campaign_analysis",
            "sections": [
                {"key": "basic_info", "title": "基本信息"},
                {"key": "political_career", "title": "从政履历"},
                {"key": "education", "title": "教育背景"},
                {"key": "policy_positions", "title": "政策主张"},
                {"key": "network", "title": "关系网络"},
                {"key": "editorial_notes", "title": "编辑评注"},
            ],
        },
        "政策立场分析报告": {
            "report_type": "policy_analysis",
            "sections": [
                {"key": "basic_info", "title": "基本信息"},
                {"key": "political_career", "title": "从政履历"},
                {"key": "education", "title": "教育背景"},
                {"key": "policy_positions", "title": "政策主张"},
                {"key": "network", "title": "关系网络"},
                {"key": "editorial_notes", "title": "编辑评注"},
            ],
        },
    }
    db = SessionLocal()
    try:
        for name, config in template_map.items():
            existing = db.query(ReportTemplate).filter(ReportTemplate.name == name).first()
            if not existing:
                db.add(ReportTemplate(
                    name=name,
                    report_type=config["report_type"],
                    is_custom=False,
                    section_config=json.dumps(config["sections"], ensure_ascii=False),
                ))
        db.commit()
    finally:
        db.close()
