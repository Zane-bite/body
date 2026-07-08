import json
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional
from database import get_db
from models import Opinion, OpinionTopicCategory, OpinionTopic, OpinionMaterial, OpinionAuditLog
from pydantic import BaseModel

router = APIRouter(prefix="/api/opinions", tags=["opinions"])

class OpinionCreate(BaseModel):
    person_id: int
    material_id: Optional[int] = None
    topic_category_id: Optional[int] = None
    topic_id: Optional[int] = None
    topic: str
    summary: str
    key_quote: Optional[str] = None
    quote_candidates: Optional[list[str]] = None
    source_url: str
    source_platform: str
    source_published_at: str
    reviewer_notes: Optional[str] = None

class OpinionUpdate(BaseModel):
    topic_category_id: Optional[int] = None
    topic_id: Optional[int] = None
    topic: Optional[str] = None
    summary: Optional[str] = None
    key_quote: Optional[str] = None
    quote_candidates: Optional[list[str]] = None
    source_url: Optional[str] = None
    source_platform: Optional[str] = None
    source_published_at: Optional[str] = None
    reviewer_notes: Optional[str] = None
    review_status: Optional[str] = None


class TopicCategoryCreate(BaseModel):
    name: str


class TopicCreate(BaseModel):
    category_id: int
    name: str


class MaterialCreate(BaseModel):
    person_id: int
    title: str
    material_type: str
    raw_text: str


class ReviewRequest(BaseModel):
    reviewer_notes: Optional[str] = None


def log_action(db: Session, person_id: int, entity_type: str, entity_id: int, action: str, detail: Optional[str] = None):
    db.add(OpinionAuditLog(
        person_id=person_id,
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        detail=detail,
    ))


def normalize_opinion_payload(data: dict) -> dict:
    payload = dict(data)
    candidates = payload.get("quote_candidates")
    if isinstance(candidates, list):
        payload["quote_candidates"] = json.dumps([str(item).strip() for item in candidates if str(item).strip()], ensure_ascii=False)
    elif candidates is None:
        payload["quote_candidates"] = None
    status = payload.get("review_status")
    if status in {"pending", "reviewed"}:
        payload["review_status"] = "approved" if status == "reviewed" else "ai_draft"
    return payload


def ensure_source_fields(payload: dict):
    for field in ["source_url", "source_platform", "source_published_at"]:
        value = payload.get(field)
        if not isinstance(value, str) or not value.strip():
            raise HTTPException(status_code=400, detail=f"{field} 不能为空")


def opinion_to_dict(o: Opinion) -> dict:
    try:
        quote_candidates = json.loads(o.quote_candidates) if o.quote_candidates else []
    except json.JSONDecodeError:
        quote_candidates = []
    return {
        "id": o.id,
        "person_id": o.person_id,
        "material_id": o.material_id,
        "topic_category_id": o.topic_category_id,
        "topic_id": o.topic_id,
        "topic": o.topic,
        "summary": o.summary,
        "key_quote": o.key_quote,
        "quote_candidates": quote_candidates,
        "source_url": o.source_url,
        "source_platform": o.source_platform,
        "source_published_at": o.source_published_at,
        "reviewer_notes": o.reviewer_notes,
        "review_status": o.review_status,
        "source_checked_at": str(o.source_checked_at) if o.source_checked_at else None,
        "approved_at": str(o.approved_at) if o.approved_at else None,
        "created_at": str(o.created_at) if o.created_at else None,
    }


@router.get("/topics")
def list_topics(db: Session = Depends(get_db)):
    categories = db.query(OpinionTopicCategory).order_by(OpinionTopicCategory.sort_order.asc(), OpinionTopicCategory.id.asc()).all()
    result = []
    for category in categories:
        topics = db.query(OpinionTopic).filter(OpinionTopic.category_id == category.id).order_by(OpinionTopic.sort_order.asc(), OpinionTopic.id.asc()).all()
        result.append({
            "id": category.id,
            "name": category.name,
            "is_custom": category.is_custom,
            "topics": [{"id": topic.id, "name": topic.name, "is_custom": topic.is_custom} for topic in topics],
        })
    return result


@router.post("/topics/categories")
def create_topic_category(data: TopicCategoryCreate, db: Session = Depends(get_db)):
    name = data.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="类目名称不能为空")
    exists = db.query(OpinionTopicCategory).filter(OpinionTopicCategory.name == name).first()
    if exists:
        raise HTTPException(status_code=400, detail="类目已存在")
    category = OpinionTopicCategory(name=name, is_custom=True, sort_order=999)
    db.add(category)
    db.commit()
    db.refresh(category)
    return {"id": category.id, "name": category.name, "is_custom": category.is_custom}


@router.put("/topics/categories/{category_id}")
def update_topic_category(category_id: int, data: TopicCategoryCreate, db: Session = Depends(get_db)):
    category = db.query(OpinionTopicCategory).filter(OpinionTopicCategory.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="类目不存在")
    if not category.is_custom:
        raise HTTPException(status_code=400, detail="标准类目不可编辑")
    category.name = data.name.strip()
    db.commit()
    db.refresh(category)
    return {"id": category.id, "name": category.name, "is_custom": category.is_custom}


@router.delete("/topics/categories/{category_id}")
def delete_topic_category(category_id: int, db: Session = Depends(get_db)):
    category = db.query(OpinionTopicCategory).filter(OpinionTopicCategory.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="类目不存在")
    if not category.is_custom:
        raise HTTPException(status_code=400, detail="标准类目不可删除")
    topic_count = db.query(OpinionTopic).filter(OpinionTopic.category_id == category_id).count()
    opinion_count = db.query(Opinion).filter(Opinion.topic_category_id == category_id).count()
    if topic_count or opinion_count:
        raise HTTPException(status_code=400, detail="存在关联内容，不可删除")
    db.delete(category)
    db.commit()
    return {"message": "已删除"}


@router.post("/topics")
def create_topic(data: TopicCreate, db: Session = Depends(get_db)):
    category = db.query(OpinionTopicCategory).filter(OpinionTopicCategory.id == data.category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="类目不存在")
    topic = OpinionTopic(category_id=data.category_id, name=data.name.strip(), is_custom=True, sort_order=999)
    db.add(topic)
    db.commit()
    db.refresh(topic)
    return {"id": topic.id, "name": topic.name, "category_id": topic.category_id, "is_custom": topic.is_custom}


@router.delete("/topics/{topic_id}")
def delete_topic(topic_id: int, db: Session = Depends(get_db)):
    topic = db.query(OpinionTopic).filter(OpinionTopic.id == topic_id).first()
    if not topic:
        raise HTTPException(status_code=404, detail="议题不存在")
    if not topic.is_custom:
        raise HTTPException(status_code=400, detail="标准议题不可删除")
    opinion_count = db.query(Opinion).filter(Opinion.topic_id == topic_id).count()
    if opinion_count:
        raise HTTPException(status_code=400, detail="存在关联内容，不可删除")
    db.delete(topic)
    db.commit()
    return {"message": "已删除"}


@router.get("/materials/person/{person_id}")
def list_materials(person_id: int, db: Session = Depends(get_db)):
    materials = db.query(OpinionMaterial).filter(OpinionMaterial.person_id == person_id).order_by(OpinionMaterial.id.desc()).all()
    return [{
        "id": item.id,
        "person_id": item.person_id,
        "title": item.title,
        "material_type": item.material_type,
        "raw_text": item.raw_text,
        "created_at": str(item.created_at) if item.created_at else None,
    } for item in materials]


@router.post("/materials")
def create_material(data: MaterialCreate, db: Session = Depends(get_db)):
    if not data.title.strip() or not data.raw_text.strip():
        raise HTTPException(status_code=400, detail="材料标题和正文不能为空")
    material = OpinionMaterial(**data.model_dump())
    db.add(material)
    db.commit()
    db.refresh(material)
    log_action(db, material.person_id, "material", material.id, "create_material", material.title)
    db.commit()
    return {
        "id": material.id,
        "person_id": material.person_id,
        "title": material.title,
        "material_type": material.material_type,
        "raw_text": material.raw_text,
        "created_at": str(material.created_at) if material.created_at else None,
    }


@router.get("/audit/person/{person_id}")
def list_audit_logs(person_id: int, db: Session = Depends(get_db)):
    logs = db.query(OpinionAuditLog).filter(OpinionAuditLog.person_id == person_id).order_by(OpinionAuditLog.id.desc()).all()
    return [{
        "id": log.id,
        "entity_type": log.entity_type,
        "entity_id": log.entity_id,
        "action": log.action,
        "detail": log.detail,
        "created_at": str(log.created_at) if log.created_at else None,
    } for log in logs]

@router.get("/person/{person_id}")
def get_opinions(person_id: int, db: Session = Depends(get_db)):
    opinions = db.query(Opinion).filter(Opinion.person_id == person_id).all()
    return [opinion_to_dict(o) for o in opinions]

@router.post("/")
def create_opinion(data: OpinionCreate, db: Session = Depends(get_db)):
    payload = normalize_opinion_payload(data.model_dump())
    ensure_source_fields(payload)
    opinion = Opinion(**payload)
    db.add(opinion)
    db.commit()
    db.refresh(opinion)
    log_action(db, opinion.person_id, "opinion", opinion.id, "create_opinion", opinion.topic)
    db.commit()
    return opinion_to_dict(opinion)

@router.post("/batch")
def create_opinions_batch(items: list[OpinionCreate], db: Session = Depends(get_db)):
    created = []
    for data in items:
        payload = normalize_opinion_payload(data.model_dump())
        ensure_source_fields(payload)
        opinion = Opinion(**payload)
        db.add(opinion)
        created.append(opinion)
    db.commit()
    for o in created:
        db.refresh(o)
        log_action(db, o.person_id, "opinion", o.id, "batch_create_opinion", o.topic)
    db.commit()
    return [opinion_to_dict(o) for o in created]

@router.put("/{opinion_id}")
def update_opinion(opinion_id: int, data: OpinionUpdate, db: Session = Depends(get_db)):
    opinion = db.query(Opinion).filter(Opinion.id == opinion_id).first()
    if not opinion:
        raise HTTPException(status_code=404, detail="观点不存在")
    payload = normalize_opinion_payload(data.model_dump(exclude_unset=True))
    merged = {
        "source_url": payload.get("source_url", opinion.source_url),
        "source_platform": payload.get("source_platform", opinion.source_platform),
        "source_published_at": payload.get("source_published_at", opinion.source_published_at),
    }
    ensure_source_fields(merged)
    for key, value in payload.items():
        setattr(opinion, key, value)
    db.commit()
    db.refresh(opinion)
    log_action(db, opinion.person_id, "opinion", opinion.id, "update_opinion", opinion.topic)
    db.commit()
    return opinion_to_dict(opinion)

@router.delete("/{opinion_id}")
def delete_opinion(opinion_id: int, db: Session = Depends(get_db)):
    opinion = db.query(Opinion).filter(Opinion.id == opinion_id).first()
    if not opinion:
        raise HTTPException(status_code=404, detail="观点不存在")
    log_action(db, opinion.person_id, "opinion", opinion.id, "delete_opinion", opinion.topic)
    db.delete(opinion)
    db.commit()
    return {"message": "已删除"}

@router.post("/{opinion_id}/verify-source")
def verify_source(opinion_id: int, data: ReviewRequest, db: Session = Depends(get_db)):
    opinion = db.query(Opinion).filter(Opinion.id == opinion_id).first()
    if not opinion:
        raise HTTPException(status_code=404, detail="观点不存在")
    ensure_source_fields({
        "source_url": opinion.source_url,
        "source_platform": opinion.source_platform,
        "source_published_at": opinion.source_published_at,
    })
    opinion.review_status = "source_verified"
    opinion.reviewer_notes = data.reviewer_notes
    opinion.source_checked_at = datetime.utcnow()
    db.commit()
    log_action(db, opinion.person_id, "opinion", opinion.id, "verify_source", data.reviewer_notes)
    db.commit()
    return {"message": "已完成来源核查"}


@router.post("/{opinion_id}/approve")
def approve_opinion(opinion_id: int, data: ReviewRequest, db: Session = Depends(get_db)):
    opinion = db.query(Opinion).filter(Opinion.id == opinion_id).first()
    if not opinion:
        raise HTTPException(status_code=404, detail="观点不存在")
    ensure_source_fields({
        "source_url": opinion.source_url,
        "source_platform": opinion.source_platform,
        "source_published_at": opinion.source_published_at,
    })
    opinion.review_status = "approved"
    opinion.reviewer_notes = data.reviewer_notes
    opinion.approved_at = datetime.utcnow()
    if not opinion.source_checked_at:
        opinion.source_checked_at = datetime.utcnow()
    db.commit()
    log_action(db, opinion.person_id, "opinion", opinion.id, "approve_opinion", data.reviewer_notes)
    db.commit()
    return {"message": "已完成人工审定"}
