from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from typing import Optional
import json
import re
from datetime import date, datetime
from database import get_db
from models import Person, Opinion, Relationship, GeneratedReport
from pydantic import BaseModel, field_validator
from typing import List

router = APIRouter(prefix="/api/persons", tags=["persons"])

class PersonCreate(BaseModel):
    name: str
    name_en: Optional[str] = None
    birth_date: Optional[str] = None
    age: Optional[int] = None
    birth_place: Optional[str] = None
    gender: Optional[str] = None
    nationality: Optional[str] = None
    ethnicity: Optional[str] = None
    current_position: Optional[str] = None
    past_positions: Optional[str] = None
    party: Optional[str] = None
    constituency: Optional[str] = None
    first_elected_year: Optional[int] = None
    reelection_count: Optional[int] = None
    incumbent_status: Optional[str] = None
    term_start: Optional[str] = None
    term_end: Optional[str] = None
    chamber: Optional[str] = None
    committee_seats: Optional[str] = None
    education: Optional[str] = None
    education_institution: Optional[str] = None
    education_degree: Optional[str] = None
    education_major: Optional[str] = None
    education_year: Optional[str] = None
    career_history: Optional[str] = None
    pre_political_career: Optional[str] = None
    organizations: Optional[str] = None
    spouse: Optional[str] = None
    children: Optional[str] = None
    allies: Optional[str] = None
    opponents: Optional[str] = None
    source_url: Optional[str] = None
    photo_url: Optional[str] = None
    notes: Optional[str] = None
    tags: Optional[str] = None
    political_positioning: Optional[str] = None
    core_issue_tags: Optional[str] = None
    governing_style: Optional[str] = None
    background_tags: Optional[str] = None
    status: Optional[str] = "draft"

    @field_validator("age", "first_elected_year", "reelection_count", mode="before")
    @classmethod
    def normalize_int_fields(cls, value):
        if value in {"", None}:
            return None
        if isinstance(value, str):
            text = value.strip()
            if not text:
                return None
            match = re.search(r"\d{1,4}", text)
            if match:
                return int(match.group())
        return value

class PersonUpdate(PersonCreate):
    pass

class RelationshipCreate(BaseModel):
    related_name: str
    target_person_id: Optional[int] = None
    target_type: Optional[str] = "person"
    relation_type: Optional[str] = None
    confidence: Optional[float] = 0.5
    description: Optional[str] = None
    source_url: Optional[str] = None
    review_status: Optional[str] = "confirmed"
    reviewer_notes: Optional[str] = None


class RelationshipUpdate(BaseModel):
    related_name: Optional[str] = None
    target_person_id: Optional[int] = None
    target_type: Optional[str] = None
    relation_type: Optional[str] = None
    confidence: Optional[float] = None
    description: Optional[str] = None
    source_url: Optional[str] = None
    reviewer_notes: Optional[str] = None


RELATION_TYPES = {"colleague", "ally", "opponent", "donor", "mentor_student", "family"}
TARGET_TYPES = {"person", "organization", "region"}
RELATION_REVIEW_STATUSES = {"ai_draft", "confirmed"}


def normalize_status(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    text = value.strip().lower()
    mapping = {
        "现任": "incumbent",
        "在任": "incumbent",
        "incumbent": "incumbent",
        "前任": "former",
        "卸任": "former",
        "former": "former",
    }
    return mapping.get(text, value.strip())


def normalize_person_payload(payload: dict) -> dict:
    normalized = dict(payload)
    normalized["incumbent_status"] = normalize_status(normalized.get("incumbent_status"))
    return normalized


def validate_relationship_payload(payload: dict):
    target_type = payload.get("target_type")
    if target_type is not None and target_type not in TARGET_TYPES:
        raise HTTPException(status_code=400, detail="节点类型仅支持人物、机构、地区")
    relation_type = payload.get("relation_type")
    if relation_type is not None and relation_type not in RELATION_TYPES:
        raise HTTPException(status_code=400, detail="关系类型不在允许范围内")
    review_status = payload.get("review_status")
    if review_status is not None and review_status not in RELATION_REVIEW_STATUSES:
        raise HTTPException(status_code=400, detail="审核状态不在允许范围内")
    confidence = payload.get("confidence")
    if confidence is not None and (confidence < 0 or confidence > 1):
        raise HTTPException(status_code=400, detail="可信度需在 0 到 1 之间")


def relationship_to_dict(rel: Relationship) -> dict:
    return {
        "id": rel.id,
        "related_name": rel.related_name,
        "target_person_id": rel.target_person_id,
        "target_type": rel.target_type,
        "relation_type": rel.relation_type,
        "confidence": rel.confidence,
        "description": rel.description,
        "source_url": rel.source_url,
        "review_status": rel.review_status or "confirmed",
        "reviewer_notes": rel.reviewer_notes,
        "reviewed_at": str(rel.reviewed_at) if rel.reviewed_at else None,
    }

@router.get("/")
def list_persons(
    search: Optional[str] = None,
    gender: Optional[str] = None,
    nationality: Optional[str] = None,
    ethnicity: Optional[str] = None,
    party: Optional[str] = None,
    position_type: Optional[str] = None,
    constituency: Optional[str] = None,
    chamber: Optional[str] = None,
    committee_keyword: Optional[str] = None,
    first_elected_year_min: Optional[int] = None,
    first_elected_year_max: Optional[int] = None,
    reelection_count_min: Optional[int] = None,
    reelection_count_max: Optional[int] = None,
    incumbent_status: Optional[str] = None,
    education_degree: Optional[str] = None,
    education_institution: Optional[str] = None,
    organization: Optional[str] = None,
    spouse: Optional[str] = None,
    ally: Optional[str] = None,
    opponent: Optional[str] = None,
    tags: Optional[str] = None,
    research_tags: Optional[str] = None,
    political_positioning: Optional[str] = None,
    governing_style: Optional[str] = None,
    core_issue_tag: Optional[str] = None,
    background_tag: Optional[str] = None,
    age_min: Optional[int] = None,
    age_max: Optional[int] = None,
    completeness_min: Optional[int] = None,
    completeness_max: Optional[int] = None,
    sort_fields: Optional[str] = None,
    sort_by: Optional[str] = "created_at",
    sort_order: Optional[str] = "desc",
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db)
):
    query = db.query(Person)

    if search:
        query = query.filter(or_(
            Person.name.contains(search),
            Person.name_en.contains(search),
            Person.nationality.contains(search),
            Person.party.contains(search),
            Person.current_position.contains(search),
            Person.ethnicity.contains(search),
            Person.constituency.contains(search),
            Person.chamber.contains(search),
            Person.education_institution.contains(search),
            Person.education_degree.contains(search),
            Person.education_major.contains(search),
            Person.organizations.contains(search),
            Person.spouse.contains(search),
            Person.children.contains(search),
            Person.allies.contains(search),
            Person.opponents.contains(search),
            Person.tags.contains(search),
        ))
    if gender:
        query = query.filter(Person.gender == gender)
    if nationality:
        query = query.filter(Person.nationality.contains(nationality))
    if ethnicity:
        query = query.filter(Person.ethnicity.contains(ethnicity))
    if party:
        query = query.filter(Person.party.contains(party))
    if position_type:
        query = query.filter(Person.current_position.contains(position_type))
    if constituency:
        query = query.filter(Person.constituency.contains(constituency))
    if chamber:
        query = query.filter(Person.chamber.contains(chamber))
    if committee_keyword:
        query = query.filter(Person.committee_seats.contains(committee_keyword))
    if first_elected_year_min is not None:
        query = query.filter(Person.first_elected_year >= first_elected_year_min)
    if first_elected_year_max is not None:
        query = query.filter(Person.first_elected_year <= first_elected_year_max)
    if reelection_count_min is not None:
        query = query.filter(Person.reelection_count >= reelection_count_min)
    if reelection_count_max is not None:
        query = query.filter(Person.reelection_count <= reelection_count_max)
    if education_degree:
        query = query.filter(Person.education_degree.contains(education_degree))
    if education_institution:
        query = query.filter(Person.education_institution.contains(education_institution))
    if organization:
        query = query.filter(Person.organizations.contains(organization))
    if spouse:
        query = query.filter(Person.spouse.contains(spouse))
    if ally:
        query = query.filter(Person.allies.contains(ally))
    if opponent:
        query = query.filter(Person.opponents.contains(opponent))
    if tags:
        query = query.filter(Person.tags.contains(tags))
    if political_positioning:
        query = query.filter(Person.political_positioning.contains(political_positioning))
    if governing_style:
        query = query.filter(Person.governing_style.contains(governing_style))
    if core_issue_tag:
        query = query.filter(Person.core_issue_tags.contains(core_issue_tag))
    if background_tag:
        query = query.filter(Person.background_tags.contains(background_tag))
    selected_research_tags = [item.strip() for item in (research_tags or "").split(",") if item.strip()]
    for tag in selected_research_tags:
        query = query.filter(or_(
            Person.tags.contains(tag),
            Person.political_positioning.contains(tag),
            Person.core_issue_tags.contains(tag),
            Person.governing_style.contains(tag),
            Person.background_tags.contains(tag),
            Person.organizations.contains(tag),
            Person.committee_seats.contains(tag),
        ))

    persons = query.all()
    persons = [
        p for p in persons
        if matches_age_range(get_person_age(p), age_min, age_max)
    ]
    if incumbent_status:
        persons = [
            p for p in persons
            if get_person_incumbent_status(p) == incumbent_status
        ]
    if completeness_min is not None or completeness_max is not None:
        persons = [
            p for p in persons
            if matches_age_range(get_person_completeness_rate(p), completeness_min, completeness_max)
        ]

    persons = apply_sorting(persons, parse_sort_fields(sort_fields, sort_by, sort_order))

    total = len(persons)
    start = (page - 1) * page_size
    end = start + page_size
    return {"total": total, "items": [person_to_dict(p) for p in persons[start:end]]}

@router.get("/{person_id}")
def get_person(person_id: int, db: Session = Depends(get_db)):
    person = db.query(Person).filter(Person.id == person_id).first()
    if not person:
        raise HTTPException(status_code=404, detail="人物不存在")
    result = person_to_dict(person)
    result["opinions"] = [
        {"id": o.id, "topic": o.topic, "summary": o.summary,
         "source_url": o.source_url, "review_status": o.review_status}
        for o in person.opinions
    ]
    result["relationships"] = [
        relationship_to_dict(r)
        for r in person.relationships_from
    ]
    return result

@router.post("/")
def create_person(data: PersonCreate, db: Session = Depends(get_db)):
    person = Person(**normalize_person_payload(data.model_dump()))
    db.add(person)
    db.commit()
    db.refresh(person)
    return person_to_dict(person)

@router.put("/{person_id}")
def update_person(person_id: int, data: PersonUpdate, db: Session = Depends(get_db)):
    person = db.query(Person).filter(Person.id == person_id).first()
    if not person:
        raise HTTPException(status_code=404, detail="人物不存在")
    for key, value in normalize_person_payload(data.model_dump(exclude_unset=True)).items():
        setattr(person, key, value)
    db.commit()
    db.refresh(person)
    return person_to_dict(person)

@router.delete("/{person_id}")
def delete_person(person_id: int, db: Session = Depends(get_db)):
    person = db.query(Person).filter(Person.id == person_id).first()
    if not person:
        raise HTTPException(status_code=404, detail="人物不存在")
    reports = db.query(GeneratedReport).filter(GeneratedReport.person_id == person_id).all()
    for report in reports:
        db.delete(report)
    db.delete(person)
    db.commit()
    return {"message": "已删除"}

@router.post("/{person_id}/confirm")
def confirm_person(person_id: int, db: Session = Depends(get_db)):
    person = db.query(Person).filter(Person.id == person_id).first()
    if not person:
        raise HTTPException(status_code=404, detail="人物不存在")
    person.status = "confirmed"
    db.commit()
    return {"message": "已确认入库"}

@router.post("/{person_id}/relationships")
def add_relationship(person_id: int, data: RelationshipCreate, db: Session = Depends(get_db)):
    person = db.query(Person).filter(Person.id == person_id).first()
    if not person:
        raise HTTPException(status_code=404, detail="人物不存在")
    payload = data.model_dump()
    payload["review_status"] = payload.get("review_status") or "confirmed"
    validate_relationship_payload(payload)
    if payload["review_status"] == "confirmed":
        payload["reviewed_at"] = datetime.utcnow()
    rel = Relationship(person_id=person_id, **payload)
    db.add(rel)
    db.commit()
    db.refresh(rel)
    return relationship_to_dict(rel)


@router.put("/{person_id}/relationships/{rel_id}")
def update_relationship(person_id: int, rel_id: int, data: RelationshipUpdate, db: Session = Depends(get_db)):
    rel = db.query(Relationship).filter(
        Relationship.id == rel_id, Relationship.person_id == person_id
    ).first()
    if not rel:
        raise HTTPException(status_code=404, detail="关系不存在")
    payload = data.model_dump(exclude_unset=True)
    if "related_name" in payload and not (payload["related_name"] or "").strip():
        raise HTTPException(status_code=400, detail="关联对象不能为空")
    validate_relationship_payload(payload)
    for key, value in payload.items():
        setattr(rel, key, value)
    db.commit()
    db.refresh(rel)
    return relationship_to_dict(rel)


@router.post("/{person_id}/relationships/{rel_id}/confirm")
def confirm_relationship(person_id: int, rel_id: int, db: Session = Depends(get_db)):
    rel = db.query(Relationship).filter(
        Relationship.id == rel_id, Relationship.person_id == person_id
    ).first()
    if not rel:
        raise HTTPException(status_code=404, detail="关系不存在")
    rel.review_status = "confirmed"
    rel.reviewed_at = datetime.utcnow()
    db.commit()
    db.refresh(rel)
    return relationship_to_dict(rel)

@router.delete("/{person_id}/relationships/{rel_id}")
def delete_relationship(person_id: int, rel_id: int, db: Session = Depends(get_db)):
    rel = db.query(Relationship).filter(
        Relationship.id == rel_id, Relationship.person_id == person_id
    ).first()
    if not rel:
        raise HTTPException(status_code=404, detail="关系不存在")
    db.delete(rel)
    db.commit()
    return {"message": "已删除"}

@router.get("/compare/batch")
def compare_persons(ids: str, db: Session = Depends(get_db)):
    id_list = [int(i) for i in ids.split(",") if i.strip().isdigit()]
    if len(id_list) < 2 or len(id_list) > 10:
        raise HTTPException(status_code=400, detail="请在 2 到 10 人之间进行对比")
    persons = db.query(Person).filter(Person.id.in_(id_list)).all()
    person_map = {p.id: p for p in persons}
    return [person_to_dict(person_map[i]) for i in id_list if i in person_map]


def get_person_age(p: Person) -> Optional[int]:
    if p.age is not None:
        return p.age
    if not p.birth_date:
        return None
    year_match = re.search(r"(19|20)\d{2}", p.birth_date)
    if not year_match:
        return None
    birth_year = int(year_match.group())
    age = date.today().year - birth_year
    return age if 0 <= age <= 130 else None


def matches_age_range(age: Optional[int], age_min: Optional[int], age_max: Optional[int]) -> bool:
    if age is None:
        return age_min is None and age_max is None
    if age_min is not None and age < age_min:
        return False
    if age_max is not None and age > age_max:
        return False
    return True


def get_person_incumbent_status(p: Person) -> Optional[str]:
    if p.incumbent_status:
        return normalize_status(p.incumbent_status)
    term_end = (p.term_end or "").strip()
    if term_end in {"在任", "现任"}:
        return "incumbent"
    if term_end:
        return "former"
    return None


COMPLETENESS_FIELDS = [
    "name", "birth_date", "age", "gender", "nationality", "ethnicity",
    "party", "current_position", "constituency", "chamber", "committee_seats",
    "first_elected_year", "reelection_count", "incumbent_status",
    "education_degree", "education_institution",
    "pre_political_career", "organizations",
    "spouse", "children", "allies", "opponents",
]


def get_person_completeness_count(p: Person) -> int:
    count = 0
    for field in COMPLETENESS_FIELDS:
        value = getattr(p, field, None)
        if isinstance(value, str):
            if value.strip():
                count += 1
        elif value is not None:
            count += 1
    return count


def get_person_completeness_rate(p: Person) -> int:
    return round(get_person_completeness_count(p) / len(COMPLETENESS_FIELDS) * 100)


SORTABLE_FIELDS = {
    "id", "name", "name_en", "birth_date", "age", "birth_place", "gender", "nationality",
    "ethnicity", "current_position", "party", "constituency", "first_elected_year",
    "reelection_count", "incumbent_status", "term_start", "term_end", "chamber",
    "committee_seats", "education_degree", "education_institution", "organizations",
    "spouse", "status", "completeness_rate", "completeness_count", "created_at", "updated_at",
}


def parse_sort_fields(sort_fields: Optional[str], sort_by: Optional[str], sort_order: Optional[str]) -> list[dict]:
    if sort_fields:
        try:
            raw = json.loads(sort_fields)
            if isinstance(raw, list):
                result = []
                for item in raw:
                    if not isinstance(item, dict):
                        continue
                    field = str(item.get("field", "")).strip()
                    order = str(item.get("order", "asc")).lower()
                    if field in SORTABLE_FIELDS and order in {"asc", "desc"}:
                        result.append({"field": field, "order": order})
                if result:
                    return result
        except json.JSONDecodeError:
            pass
    field = sort_by if sort_by in SORTABLE_FIELDS else "created_at"
    order = sort_order if sort_order in {"asc", "desc"} else "desc"
    return [{"field": field, "order": order}]


def get_person_sort_value(p: Person, field: str):
    if field == "age":
        return get_person_age(p)
    if field == "incumbent_status":
        return get_person_incumbent_status(p)
    if field == "completeness_rate":
        return get_person_completeness_rate(p)
    if field == "completeness_count":
        return get_person_completeness_count(p)
    return getattr(p, field, None)


def normalize_sort_value(value):
    if isinstance(value, str):
        return value.strip().lower()
    return value


def apply_sorting(persons: list[Person], sort_specs: list[dict]) -> list[Person]:
    sorted_persons = list(persons)
    for spec in reversed(sort_specs):
        field = spec["field"]
        reverse = spec["order"] == "desc"
        with_value = [p for p in sorted_persons if get_person_sort_value(p, field) not in {None, ""}]
        without_value = [p for p in sorted_persons if get_person_sort_value(p, field) in {None, ""}]
        with_value.sort(key=lambda p: normalize_sort_value(get_person_sort_value(p, field)), reverse=reverse)
        sorted_persons = with_value + without_value
    return sorted_persons

def person_to_dict(p: Person) -> dict:
    return {
        "id": p.id,
        "name": p.name,
        "name_en": p.name_en,
        "birth_date": p.birth_date,
        "age": get_person_age(p),
        "birth_place": p.birth_place,
        "gender": p.gender,
        "nationality": p.nationality,
        "ethnicity": p.ethnicity,
        "current_position": p.current_position,
        "past_positions": p.past_positions,
        "party": p.party,
        "constituency": p.constituency,
        "first_elected_year": p.first_elected_year,
        "reelection_count": p.reelection_count,
        "incumbent_status": get_person_incumbent_status(p),
        "term_start": p.term_start,
        "term_end": p.term_end,
        "chamber": p.chamber,
        "committee_seats": p.committee_seats,
        "education": p.education,
        "education_institution": p.education_institution,
        "education_degree": p.education_degree,
        "education_major": p.education_major,
        "education_year": p.education_year,
        "career_history": p.career_history,
        "pre_political_career": p.pre_political_career,
        "organizations": p.organizations,
        "spouse": p.spouse,
        "children": p.children,
        "allies": p.allies,
        "opponents": p.opponents,
        "source_url": p.source_url,
        "photo_url": p.photo_url,
        "notes": p.notes,
        "tags": p.tags,
        "political_positioning": p.political_positioning,
        "core_issue_tags": p.core_issue_tags,
        "governing_style": p.governing_style,
        "background_tags": p.background_tags,
        "status": p.status,
        "completeness_count": get_person_completeness_count(p),
        "completeness_total": len(COMPLETENESS_FIELDS),
        "completeness_rate": get_person_completeness_rate(p),
        "created_at": str(p.created_at) if p.created_at else None,
        "updated_at": str(p.updated_at) if p.updated_at else None,
    }
