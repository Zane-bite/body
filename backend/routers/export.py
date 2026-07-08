from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import Optional
import io
import csv
import openpyxl
import re
from datetime import date
from database import get_db
from models import Person
from sqlalchemy import or_
from routers.persons import (
    apply_sorting,
    parse_sort_fields,
    get_person_age,
    get_person_incumbent_status,
    get_person_completeness_rate,
)

router = APIRouter(prefix="/api/export", tags=["export"])

def matches_age_range(age: Optional[int], age_min: Optional[int], age_max: Optional[int]) -> bool:
    if age is None:
        return age_min is None and age_max is None
    if age_min is not None and age < age_min:
        return False
    if age_max is not None and age > age_max:
        return False
    return True


def get_filtered_persons(
    db,
    search=None,
    gender=None,
    nationality=None,
    ethnicity=None,
    party=None,
    position_type=None,
    constituency=None,
    chamber=None,
    committee_keyword=None,
    first_elected_year_min=None,
    first_elected_year_max=None,
    reelection_count_min=None,
    reelection_count_max=None,
    incumbent_status=None,
    education_degree=None,
    education_institution=None,
    organization=None,
    spouse=None,
    ally=None,
    opponent=None,
    age_min=None,
    age_max=None,
    completeness_min=None,
    completeness_max=None,
    sort_fields=None,
    sort_by="created_at",
    sort_order="desc",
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
    persons = query.all()
    if age_min is not None or age_max is not None:
        persons = [p for p in persons if matches_age_range(get_person_age(p), age_min, age_max)]
    if incumbent_status:
        persons = [p for p in persons if get_person_incumbent_status(p) == incumbent_status]
    if completeness_min is not None or completeness_max is not None:
        persons = [p for p in persons if matches_age_range(get_person_completeness_rate(p), completeness_min, completeness_max)]
    return apply_sorting(persons, parse_sort_fields(sort_fields, sort_by, sort_order))

HEADERS = [
    "ID", "姓名", "英文名", "出生日期", "年龄", "性别", "国籍", "族裔", "当前职务", "党派",
    "选区", "所属院/机构", "所属委员会", "首次当选年份", "连任次数", "任职状态",
    "最高学历院校", "最高学位", "专业", "任职机构", "配偶", "盟友", "对手",
    "字段完整率", "教育背景", "来源URL", "状态", "录入时间"
]

def person_row(p):
    return [p.id, p.name, p.name_en or "", p.birth_date or "", get_person_age(p) or "", p.gender or "",
            p.nationality or "", p.ethnicity or "", p.current_position or "", p.party or "",
            p.constituency or "", p.chamber or "", p.committee_seats or "", p.first_elected_year or "",
            p.reelection_count if p.reelection_count is not None else "", get_person_incumbent_status(p) or "",
            p.education_institution or "", p.education_degree or "",
            p.education_major or "", p.organizations or "", p.spouse or "", p.allies or "", p.opponents or "",
            f"{get_person_completeness_rate(p)}%", p.education or "", p.source_url or "", p.status or "",
            str(p.created_at)[:19] if p.created_at else ""]

@router.get("/csv")
def export_csv(
    search: Optional[str] = None, gender: Optional[str] = None,
    nationality: Optional[str] = None, ethnicity: Optional[str] = None,
    party: Optional[str] = None, position_type: Optional[str] = None,
    constituency: Optional[str] = None, chamber: Optional[str] = None,
    committee_keyword: Optional[str] = None,
    first_elected_year_min: Optional[int] = None, first_elected_year_max: Optional[int] = None,
    reelection_count_min: Optional[int] = None, reelection_count_max: Optional[int] = None,
    incumbent_status: Optional[str] = None,
    education_degree: Optional[str] = None,
    education_institution: Optional[str] = None, organization: Optional[str] = None,
    spouse: Optional[str] = None, ally: Optional[str] = None, opponent: Optional[str] = None,
    age_min: Optional[int] = None, age_max: Optional[int] = None,
    completeness_min: Optional[int] = None, completeness_max: Optional[int] = None,
    sort_fields: Optional[str] = None,
    sort_by: Optional[str] = "created_at",
    sort_order: Optional[str] = "desc",
    db: Session = Depends(get_db)
):
    persons = get_filtered_persons(
        db, search, gender, nationality, ethnicity, party, position_type,
        constituency, chamber, committee_keyword, first_elected_year_min, first_elected_year_max,
        reelection_count_min, reelection_count_max, incumbent_status, education_degree,
        education_institution, organization, spouse, ally, opponent, age_min, age_max,
        completeness_min, completeness_max, sort_fields, sort_by, sort_order
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(HEADERS)
    for p in persons:
        writer.writerow(person_row(p))
    buf.seek(0)
    return StreamingResponse(
        io.BytesIO(buf.getvalue().encode("utf-8-sig")),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=persons.csv"}
    )

@router.get("/excel")
def export_excel(
    search: Optional[str] = None, gender: Optional[str] = None,
    nationality: Optional[str] = None, ethnicity: Optional[str] = None,
    party: Optional[str] = None, position_type: Optional[str] = None,
    constituency: Optional[str] = None, chamber: Optional[str] = None,
    committee_keyword: Optional[str] = None,
    first_elected_year_min: Optional[int] = None, first_elected_year_max: Optional[int] = None,
    reelection_count_min: Optional[int] = None, reelection_count_max: Optional[int] = None,
    incumbent_status: Optional[str] = None,
    education_degree: Optional[str] = None,
    education_institution: Optional[str] = None, organization: Optional[str] = None,
    spouse: Optional[str] = None, ally: Optional[str] = None, opponent: Optional[str] = None,
    age_min: Optional[int] = None, age_max: Optional[int] = None,
    completeness_min: Optional[int] = None, completeness_max: Optional[int] = None,
    sort_fields: Optional[str] = None,
    sort_by: Optional[str] = "created_at",
    sort_order: Optional[str] = "desc",
    db: Session = Depends(get_db)
):
    persons = get_filtered_persons(
        db, search, gender, nationality, ethnicity, party, position_type,
        constituency, chamber, committee_keyword, first_elected_year_min, first_elected_year_max,
        reelection_count_min, reelection_count_max, incumbent_status, education_degree,
        education_institution, organization, spouse, ally, opponent, age_min, age_max,
        completeness_min, completeness_max, sort_fields, sort_by, sort_order
    )
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "人物数据"
    ws.append(HEADERS)

    # Bold header
    from openpyxl.styles import Font, PatternFill
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
        cell.font = Font(bold=True, color="FFFFFF")

    for p in persons:
        ws.append(person_row(p))

    # Auto-width
    for col in ws.columns:
        max_len = max((len(str(cell.value or "")) for cell in col), default=8)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 50)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=persons.xlsx"}
    )
