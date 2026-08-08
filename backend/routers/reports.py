from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import io
import json
import traceback
from urllib.parse import quote
from typing import Optional
from database import get_db
from models import Person, Opinion, Relationship, ReportTemplate, GeneratedReport, ReportSection
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from pydantic import BaseModel
from routers.extract import chat, parse_json

router = APIRouter(prefix="/api/reports", tags=["reports"])

RELATION_TYPE_META = {
    "colleague": {"label": "同事", "color": "#409EFF"},
    "ally": {"label": "盟友", "color": "#67C23A"},
    "opponent": {"label": "对手", "color": "#F56C6C"},
    "donor": {"label": "捐助者", "color": "#909399"},
    "mentor_student": {"label": "导师/学生", "color": "#9C6ADE"},
    "family": {"label": "家庭", "color": "#E6A23C"},
}

NODE_TYPE_META = {
    "person": {"label": "人物", "color": "#1f78b4"},
    "organization": {"label": "机构", "color": "#33a02c"},
    "region": {"label": "地区", "color": "#ff7f00"},
}

POLICY_DOMAIN_VOCAB = [
    "税收政策", "财政预算", "债务", "贸易", "医疗", "教育", "移民", "枪支管制", "堕胎",
    "国防预算", "盟友关系", "特定地区政策", "气候变化", "新能源政策", "碳排放",
]

BACKGROUND_VOCAB = [
    "法律背景", "商业背景", "学术背景", "军事背景", "律师", "法官", "商人", "企业家",
    "教授", "研究员", "军官", "退伍军人", "医生", "媒体", "公务员",
]

REQUIRED_TEMPLATE_SECTIONS = {
    "basic_info",
    "political_career",
    "education",
    "policy_positions",
    "network",
    "editorial_notes",
}

PORTRAIT_PROMPT = """你是一名政治人物画像分析助手。请根据以下资料，为人物输出结构化画像标签。

固定输出要求：
1. political_positioning 只能是：保守派 / 温和派 / 进步派 / 中间派
2. core_issue_tags 输出 3-5 个，必须优先从以下词库中选择：{domains}
3. governing_style 只能是：党内忠诚型 / 跨党合作型 / 独立路线型
4. background_tags 输出 1-4 个，优先从以下词库中选择：{backgrounds}
5. labels_summary 用 120 字以内概括画像判断依据，客观表述

人物资料：
姓名：{name}
党派：{party}
当前职务：{position}
从政履历：{career}
教育背景：{education}
从政前职业：{pre_career}
政策主张：{opinions}

只返回 JSON：
{{
  "political_positioning": "...",
  "core_issue_tags": ["...", "..."],
  "governing_style": "...",
  "background_tags": ["..."],
  "labels_summary": "..."
}}"""

REPORT_PROMPT = """你是一名政治人物报告撰写助手。请根据给定资料，为报告模板中的各章节生成正式中文内容。

要求：
1. 仅使用提供的数据，不编造事实
2. 各章节内容需与章节标题高度匹配
3. 输出内容应适合正式报告
4. “编辑评注”需给出谨慎、中性的编辑建议
5. “关系网络”章节需说明可交互关系图链接：{network_link}

人物信息：
{person_info}

政策主张：
{opinions}

关系网络摘要：
{network_summary}

模板章节：
{sections}

只返回 JSON：
{{
  "sections": [
    {{"section_key":"basic_info","section_title":"基本信息","content":"..."}},
    {{"section_key":"political_career","section_title":"从政履历","content":"..."}}
  ]
}}"""


class PortraitUpdateRequest(BaseModel):
    political_positioning: str
    core_issue_tags: list[str]
    governing_style: str
    background_tags: list[str]
    tags_summary: Optional[str] = None


class TemplateCreateRequest(BaseModel):
    name: str
    report_type: str
    sections: list[dict]


class ReportGenerateRequest(BaseModel):
    template_id: int
    title: Optional[str] = None


class ReportSectionUpdateRequest(BaseModel):
    content: Optional[str] = None
    reviewed: Optional[bool] = None
    reviewer_notes: Optional[str] = None


def person_to_portrait_dict(person: Person) -> dict:
    return {
        "political_positioning": person.political_positioning,
        "core_issue_tags": split_csv(person.core_issue_tags),
        "governing_style": person.governing_style,
        "background_tags": split_csv(person.background_tags),
        "all_tags": split_csv(person.tags),
    }


def split_csv(value: Optional[str]) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def ensure_person(db: Session, person_id: int) -> Person:
    person = db.query(Person).filter(Person.id == person_id).first()
    if not person:
        raise HTTPException(status_code=404, detail="人物不存在")
    return person


def ensure_report(db: Session, report_id: int) -> GeneratedReport:
    report = db.query(GeneratedReport).filter(GeneratedReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="报告不存在")
    return report


def build_opinion_summary(opinions: list[Opinion]) -> str:
    return "\n".join(
        f"- {op.topic}：{op.summary}（来源：{op.source_platform or '未标注'}，{op.source_url or '无URL'}）"
        for op in opinions
    ) or "暂无政策主张记录"


def build_network_summary(person: Person, relationships: list[Relationship]) -> str:
    if not relationships:
        return "暂无关系网络记录"
    parts = []
    for rel in relationships:
        relation_label = RELATION_TYPE_META.get(rel.relation_type or "", {}).get("label", rel.relation_type or "未分类")
        target_label = rel.related_name
        target_type = NODE_TYPE_META.get(rel.target_type or "person", {}).get("label", "人物")
        parts.append(f"- {target_label}（{target_type}）：{relation_label}，可信度 {round((rel.confidence or 0) * 100)}%")
    return "\n".join(parts)


def build_report_footnotes(person: Person, opinions: list[Opinion], relationships: list[Relationship]) -> list[dict]:
    footnotes = []
    if person.source_url:
        footnotes.append({
            "label": "基本资料来源",
            "url": person.source_url,
            "platform": "人物基础资料",
            "published_at": "",
        })
    for op in opinions:
        if op.source_url:
            footnotes.append({
                "label": f"{op.topic}",
                "url": op.source_url,
                "platform": op.source_platform or "未标注平台",
                "published_at": op.source_published_at or "",
            })
    for rel in relationships:
        if rel.source_url:
            footnotes.append({
                "label": f"关系：{rel.related_name}",
                "url": rel.source_url,
                "platform": "关系来源",
                "published_at": "",
            })
    return footnotes


def build_default_section_content(section_key: str, person: Person, opinions: list[Opinion], relationships: list[Relationship]) -> str:
    if section_key == "basic_info":
        return "\n".join([
            f"姓名：{person.name}",
            f"英文名：{person.name_en or '—'}",
            f"出生日期：{person.birth_date or '—'}",
            f"性别：{person.gender or '—'}",
            f"国籍：{person.nationality or '—'}",
            f"当前职务：{person.current_position or '—'}",
            f"所属党派：{person.party or '—'}",
        ])
    if section_key == "political_career":
        return person.career_history or person.past_positions or "暂无完整从政履历"
    if section_key == "education":
        return person.education or "暂无教育背景记录"
    if section_key == "policy_positions":
        return build_opinion_summary(opinions)
    if section_key == "network":
        return build_network_summary(person, relationships) + f"\n\n交互关系图链接：/report/{person.id}"
    if section_key == "editorial_notes":
        return person.notes or "暂无编辑评注，建议结合最新公开材料继续补充。"
    return "暂无内容"


def report_to_dict(report: GeneratedReport) -> dict:
    try:
        footnotes = json.loads(report.source_footnotes) if report.source_footnotes else []
    except json.JSONDecodeError:
        footnotes = []
    sections = sorted(report.sections, key=lambda item: item.sort_order)
    return {
        "id": report.id,
        "person_id": report.person_id,
        "template_id": report.template_id,
        "title": report.title,
        "report_type": report.report_type,
        "status": report.status,
        "source_footnotes": footnotes,
        "network_snapshot_url": report.network_snapshot_url,
        "sections": [
            {
                "id": section.id,
                "section_key": section.section_key,
                "section_title": section.section_title,
                "content": section.content,
                "footnotes": json.loads(section.footnotes) if section.footnotes else [],
                "reviewed": section.reviewed,
                "reviewer_notes": section.reviewer_notes,
                "sort_order": section.sort_order,
            }
            for section in sections
        ],
        "created_at": str(report.created_at) if report.created_at else None,
        "updated_at": str(report.updated_at) if report.updated_at else None,
    }


def template_to_dict(template: ReportTemplate) -> dict:
    try:
        sections = json.loads(template.section_config)
    except json.JSONDecodeError:
        sections = []
    return {
        "id": template.id,
        "name": template.name,
        "report_type": template.report_type,
        "is_custom": template.is_custom,
        "sections": sections,
    }


def report_belongs_to_person(report: GeneratedReport, person: Person) -> bool:
    # If a person record was deleted and a new person later reused the same integer ID,
    # older reports can become incorrectly attached. Filter out reports older than
    # the current person's creation time to avoid showing orphaned historical reports.
    if person.created_at and report.created_at and report.created_at < person.created_at:
        return False
    return True


def validate_template_sections(sections: list[dict]):
    section_keys = {item.get("key") for item in sections if isinstance(item, dict)}
    missing = REQUIRED_TEMPLATE_SECTIONS - section_keys
    if missing:
        raise HTTPException(status_code=400, detail=f"模板必须包含固定章节：{', '.join(sorted(REQUIRED_TEMPLATE_SECTIONS))}")


@router.get("/{person_id}/portrait")
def get_portrait(person_id: int, db: Session = Depends(get_db)):
    person = ensure_person(db, person_id)
    return person_to_portrait_dict(person)


@router.post("/{person_id}/portrait/generate")
def generate_portrait(person_id: int, db: Session = Depends(get_db)):
    person = ensure_person(db, person_id)
    opinions = db.query(Opinion).filter(Opinion.person_id == person_id).order_by(Opinion.id.desc()).all()
    try:
        raw = chat([{
            "role": "user",
            "content": PORTRAIT_PROMPT.format(
                domains="、".join(POLICY_DOMAIN_VOCAB),
                backgrounds="、".join(BACKGROUND_VOCAB),
                name=person.name,
                party=person.party or "未知",
                position=person.current_position or "未知",
                career=(person.career_history or person.past_positions or "")[:2500],
                education=(person.education or "")[:1500],
                pre_career=(person.pre_political_career or person.organizations or "")[:1500],
                opinions=build_opinion_summary(opinions)[:3500],
            )
        }], max_tokens=1200)
        data = parse_json(raw)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"画像标签生成失败：{str(e)}")

    person.political_positioning = data.get("political_positioning")
    person.core_issue_tags = ",".join(data.get("core_issue_tags", []))
    person.governing_style = data.get("governing_style")
    person.background_tags = ",".join(data.get("background_tags", []))
    merged_tags = [person.political_positioning, person.governing_style] + data.get("core_issue_tags", []) + data.get("background_tags", [])
    person.tags = ",".join([tag for tag in merged_tags if tag])
    db.commit()
    return {
        **person_to_portrait_dict(person),
        "tags_summary": data.get("labels_summary"),
    }


@router.put("/{person_id}/portrait")
def update_portrait(person_id: int, data: PortraitUpdateRequest, db: Session = Depends(get_db)):
    person = ensure_person(db, person_id)
    person.political_positioning = data.political_positioning
    person.core_issue_tags = ",".join(data.core_issue_tags)
    person.governing_style = data.governing_style
    person.background_tags = ",".join(data.background_tags)
    merged_tags = [data.political_positioning, data.governing_style] + data.core_issue_tags + data.background_tags
    person.tags = ",".join([tag for tag in merged_tags if tag])
    if data.tags_summary:
        person.notes = (person.notes or "") + ("\n" if person.notes else "") + f"画像校对说明：{data.tags_summary}"
    db.commit()
    return person_to_portrait_dict(person)


@router.get("/templates")
def list_report_templates(db: Session = Depends(get_db)):
    templates = db.query(ReportTemplate).order_by(ReportTemplate.is_custom.asc(), ReportTemplate.id.asc()).all()
    return [template_to_dict(item) for item in templates]


@router.post("/templates")
def create_report_template(data: TemplateCreateRequest, db: Session = Depends(get_db)):
    if not data.name.strip():
        raise HTTPException(status_code=400, detail="模板名称不能为空")
    validate_template_sections(data.sections)
    exists = db.query(ReportTemplate).filter(ReportTemplate.name == data.name.strip()).first()
    if exists:
        raise HTTPException(status_code=400, detail="模板名称已存在")
    template = ReportTemplate(
        name=data.name.strip(),
        report_type=data.report_type,
        is_custom=True,
        section_config=json.dumps(data.sections, ensure_ascii=False),
    )
    db.add(template)
    db.commit()
    db.refresh(template)
    return template_to_dict(template)


@router.put("/templates/{template_id}")
def update_report_template(template_id: int, data: TemplateCreateRequest, db: Session = Depends(get_db)):
    template = db.query(ReportTemplate).filter(ReportTemplate.id == template_id).first()
    if not template:
        raise HTTPException(status_code=404, detail="模板不存在")
    if not template.is_custom:
        raise HTTPException(status_code=400, detail="标准模板不可编辑")
    validate_template_sections(data.sections)
    template.name = data.name.strip()
    template.report_type = data.report_type
    template.section_config = json.dumps(data.sections, ensure_ascii=False)
    db.commit()
    db.refresh(template)
    return template_to_dict(template)


@router.delete("/templates/{template_id}")
def delete_report_template(template_id: int, db: Session = Depends(get_db)):
    template = db.query(ReportTemplate).filter(ReportTemplate.id == template_id).first()
    if not template:
        raise HTTPException(status_code=404, detail="模板不存在")
    if not template.is_custom:
        raise HTTPException(status_code=400, detail="标准模板不可删除")
    report_count = db.query(GeneratedReport).filter(GeneratedReport.template_id == template_id).count()
    if report_count:
        raise HTTPException(status_code=400, detail="模板已有生成报告，不可删除")
    db.delete(template)
    db.commit()
    return {"message": "已删除"}


@router.get("/person/{person_id}/generated")
def list_generated_reports(person_id: int, db: Session = Depends(get_db)):
    person = ensure_person(db, person_id)
    reports = db.query(GeneratedReport).filter(GeneratedReport.person_id == person_id).order_by(GeneratedReport.id.desc()).all()
    reports = [item for item in reports if report_belongs_to_person(item, person)]
    return [report_to_dict(item) for item in reports]


@router.get("/generated/{report_id}")
def get_generated_report(report_id: int, db: Session = Depends(get_db)):
    report = ensure_report(db, report_id)
    return report_to_dict(report)


@router.post("/person/{person_id}/generate")
def generate_report(person_id: int, data: ReportGenerateRequest, db: Session = Depends(get_db)):
    person = ensure_person(db, person_id)
    template = db.query(ReportTemplate).filter(ReportTemplate.id == data.template_id).first()
    if not template:
        raise HTTPException(status_code=404, detail="模板不存在")
    opinions = db.query(Opinion).filter(Opinion.person_id == person_id).order_by(Opinion.id.desc()).all()
    relationships = db.query(Relationship).filter(Relationship.person_id == person_id).all()
    sections_config = json.loads(template.section_config)
    person_info = json.dumps({
        "name": person.name,
        "name_en": person.name_en,
        "birth_date": person.birth_date,
        "gender": person.gender,
        "nationality": person.nationality,
        "current_position": person.current_position,
        "party": person.party,
        "education": person.education,
        "career_history": person.career_history,
        "portrait": person_to_portrait_dict(person),
    }, ensure_ascii=False)
    try:
        raw = chat([{
            "role": "user",
            "content": REPORT_PROMPT.format(
                network_link=f"/report/{person_id}",
                person_info=person_info,
                opinions=build_opinion_summary(opinions)[:4000],
                network_summary=build_network_summary(person, relationships)[:2500],
                sections=json.dumps(sections_config, ensure_ascii=False),
            )
        }], max_tokens=3500)
        generated = parse_json(raw)
        generated_map = {
            item["section_key"]: item.get("content", "")
            for item in generated.get("sections", [])
            if isinstance(item, dict) and item.get("section_key")
        }
    except Exception:
        generated_map = {}

    footnotes = build_report_footnotes(person, opinions, relationships)
    report = GeneratedReport(
        person_id=person_id,
        template_id=template.id,
        title=data.title or f"{person.name} - {template.name}",
        report_type=template.report_type,
        status="in_review",
        source_footnotes=json.dumps(footnotes, ensure_ascii=False),
        network_snapshot_url=f"/report/{person_id}",
    )
    db.add(report)
    db.flush()
    for index, section in enumerate(sections_config, start=1):
        section_key = section.get("key")
        section_title = section.get("title")
        content = generated_map.get(section_key) or build_default_section_content(section_key, person, opinions, relationships)
        db.add(ReportSection(
            report_id=report.id,
            section_key=section_key,
            section_title=section_title,
            content=content,
            footnotes=json.dumps(footnotes, ensure_ascii=False),
            reviewed=False,
            sort_order=index,
        ))
    db.commit()
    db.refresh(report)
    return report_to_dict(report)


@router.put("/generated/{report_id}/sections/{section_id}")
def update_report_section(report_id: int, section_id: int, data: ReportSectionUpdateRequest, db: Session = Depends(get_db)):
    report = ensure_report(db, report_id)
    section = db.query(ReportSection).filter(ReportSection.id == section_id, ReportSection.report_id == report.id).first()
    if not section:
        raise HTTPException(status_code=404, detail="报告章节不存在")
    if data.content is not None:
        section.content = data.content
    if data.reviewed is not None:
        section.reviewed = data.reviewed
    if data.reviewer_notes is not None:
        section.reviewer_notes = data.reviewer_notes
    db.commit()
    db.refresh(section)
    report.status = "approved" if all(item.reviewed for item in report.sections) else "in_review"
    db.commit()
    return report_to_dict(report)


def ensure_exportable(report: GeneratedReport):
    if not report.sections or not all(section.reviewed for section in report.sections):
        raise HTTPException(status_code=400, detail="报告尚未完成全部章节审核，无法导出")


def build_download_headers(report_id: int, report_title: str, extension: str) -> dict[str, str]:
    ascii_filename = f"report_{report_id}.{extension}"
    utf8_filename = quote(f"{report_title}.{extension}")
    return {
        "Content-Disposition": f"attachment; filename=\"{ascii_filename}\"; filename*=UTF-8''{utf8_filename}"
    }


def create_docx_stream(report: GeneratedReport) -> io.BytesIO:
    doc = Document()
    title = doc.add_heading(report.title, level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for section in sorted(report.sections, key=lambda item: item.sort_order):
        doc.add_heading(section.section_title, level=1)
        doc.add_paragraph(section.content)
        if section.reviewer_notes:
            note = doc.add_paragraph(f"审核备注：{section.reviewer_notes}")
            note.runs[0].font.color.rgb = RGBColor(0x70, 0x70, 0x70)
            note.runs[0].font.size = Pt(9)
    try:
        footnotes = json.loads(report.source_footnotes) if report.source_footnotes else []
    except json.JSONDecodeError:
        footnotes = []
    if footnotes:
        doc.add_heading("脚注与来源", level=1)
        for index, item in enumerate(footnotes, start=1):
            paragraph = doc.add_paragraph(f"[{index}] {item.get('label', '')}，{item.get('platform', '')}，{item.get('published_at', '')}，{item.get('url', '')}")
            paragraph.runs[0].font.size = Pt(9)
    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf


def create_pdf_stream(report: GeneratedReport) -> io.BytesIO:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=18 * mm, bottomMargin=18 * mm)
    styles = getSampleStyleSheet()
    try:
        pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
        base_font = "STSong-Light"
    except Exception:
        base_font = "Helvetica"
    styles["Title"].fontName = base_font
    styles["Heading2"].fontName = base_font
    styles["Italic"].fontName = base_font
    styles.add(ParagraphStyle(name="BodyCN", fontName=base_font, fontSize=10.5, leading=16))
    story = [Paragraph(report.title, styles["Title"]), Spacer(1, 8)]
    for section in sorted(report.sections, key=lambda item: item.sort_order):
        story.append(Paragraph(section.section_title, styles["Heading2"]))
        story.append(Paragraph(section.content.replace("\n", "<br/>"), styles["BodyCN"]))
        if section.reviewer_notes:
            story.append(Paragraph(f"审核备注：{section.reviewer_notes}", styles["Italic"]))
        story.append(Spacer(1, 6))
    try:
        footnotes = json.loads(report.source_footnotes) if report.source_footnotes else []
    except json.JSONDecodeError:
        footnotes = []
    if footnotes:
        story.append(Paragraph("脚注与来源", styles["Heading2"]))
        for index, item in enumerate(footnotes, start=1):
            story.append(Paragraph(f"[{index}] {item.get('label', '')}，{item.get('platform', '')}，{item.get('published_at', '')}，{item.get('url', '')}", styles["BodyCN"]))
    doc.build(story)
    buf.seek(0)
    return buf


@router.get("/generated/{report_id}/docx")
def download_generated_report_docx(report_id: int, db: Session = Depends(get_db)):
    report = ensure_report(db, report_id)
    ensure_exportable(report)
    try:
        #region debug-point export-docx-failure
        buf = create_docx_stream(report)
        #endregion
    except Exception as exc:
        #region debug-point export-docx-failure
        print(json.dumps({
            "event": "export_docx_failure",
            "report_id": report.id,
            "title": report.title,
            "error_type": type(exc).__name__,
            "error_message": str(exc),
            "traceback": traceback.format_exc(),
        }, ensure_ascii=False))
        #endregion
        raise
    filename = f"report_{report.title}.docx"
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers=build_download_headers(report.id, report.title, "docx")
    )


@router.get("/generated/{report_id}/pdf")
def download_generated_report_pdf(report_id: int, db: Session = Depends(get_db)):
    report = ensure_report(db, report_id)
    ensure_exportable(report)
    try:
        #region debug-point export-pdf-failure
        buf = create_pdf_stream(report)
        #endregion
    except Exception as exc:
        #region debug-point export-pdf-failure
        print(json.dumps({
            "event": "export_pdf_failure",
            "report_id": report.id,
            "title": report.title,
            "error_type": type(exc).__name__,
            "error_message": str(exc),
            "traceback": traceback.format_exc(),
        }, ensure_ascii=False))
        #endregion
        raise
    filename = f"report_{report.title}.pdf"
    return StreamingResponse(
        buf,
        media_type="application/pdf",
        headers=build_download_headers(report.id, report.title, "pdf")
    )


@router.get("/{person_id}/docx")
def generate_report_docx(person_id: int, db: Session = Depends(get_db)):
    person = ensure_person(db, person_id)
    reports = db.query(GeneratedReport).filter(GeneratedReport.person_id == person_id).order_by(GeneratedReport.id.desc()).all()
    latest_report = next((item for item in reports if report_belongs_to_person(item, person)), None)
    if not latest_report:
        raise HTTPException(status_code=400, detail="尚未生成报告，请先在模块四中生成并审核")
    ensure_exportable(latest_report)
    return download_generated_report_docx(latest_report.id, db)


@router.get("/{person_id}/network")
def get_network_data(person_id: int, relation_types: Optional[str] = None, db: Session = Depends(get_db)):
    person = ensure_person(db, person_id)
    query = db.query(Relationship).filter(Relationship.person_id == person_id)
    selected_types = [item.strip() for item in (relation_types or "").split(",") if item.strip()]
    if selected_types:
        query = query.filter(Relationship.relation_type.in_(selected_types))
    rels = query.all()
    nodes = [{
        "id": f"person_{person.id}",
        "label": person.name,
        "node_type": "person",
        "route": f"/persons/{person.id}",
        "color": "#1a2744",
        "size": 34,
    }]
    edges = []
    visible_node_ids = {f"person_{person.id}"}
    for rel in rels:
        node_id = f"target_{rel.id}"
        if node_id not in visible_node_ids:
            target_type = rel.target_type or "person"
            node_color = NODE_TYPE_META.get(target_type, NODE_TYPE_META["person"])["color"]
            nodes.append({
                "id": node_id,
                "label": rel.related_name,
                "node_type": target_type,
                "route": f"/persons/{rel.target_person_id}" if target_type == "person" and rel.target_person_id else None,
                "color": node_color,
                "size": 24 if target_type == "person" else 20,
            })
            visible_node_ids.add(node_id)
        meta = RELATION_TYPE_META.get(rel.relation_type or "", {"label": rel.relation_type or "未分类", "color": "#909399"})
        confidence = max(0.0, min(1.0, rel.confidence or 0.5))
        edges.append({
            "from": f"person_{person.id}",
            "to": node_id,
            "relation_type": rel.relation_type,
            "label": meta["label"],
            "color": meta["color"],
            "confidence": confidence,
            "review_status": rel.review_status or "confirmed",
            "length": max(80, 240 - int(confidence * 140)),
        })
    return {"nodes": nodes, "edges": edges, "relation_meta": RELATION_TYPE_META, "node_meta": NODE_TYPE_META}
