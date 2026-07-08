from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel
from typing import Optional
from openai import OpenAI
import json
import os
import io
import re

router = APIRouter(prefix="/api/extract", tags=["extract"])

def get_client():
    api_key = os.environ.get("DEEPSEEK_API_KEY") or os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="未配置 DEEPSEEK_API_KEY 环境变量")

    if os.environ.get("DEEPSEEK_API_KEY"):
        return OpenAI(api_key=api_key, base_url="https://api.deepseek.com")
    else:
        # Fallback: Anthropic via openai-compatible layer not available,
        # raise clear error
        raise HTTPException(status_code=500, detail="请配置 DEEPSEEK_API_KEY 环境变量")

def get_model():
    return os.environ.get("AI_MODEL", "deepseek-chat")

def chat(messages: list, max_tokens: int = 2048) -> str:
    client = get_client()
    resp = client.chat.completions.create(
        model=get_model(),
        messages=messages,
        max_tokens=max_tokens,
        temperature=0.3,
    )
    return resp.choices[0].message.content.strip()

def parse_json(raw: str) -> dict | list:
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.rstrip("`").strip()
    return json.loads(raw)


def normalize_person_payload(payload: dict) -> dict:
    normalized = dict(payload)
    for key in ["age", "first_elected_year", "reelection_count"]:
        val = normalized.get(key)
        if isinstance(val, str):
            m = re.search(r"\d{1,4}", val)
            normalized[key] = int(m.group()) if m else None
        elif isinstance(val, (int, float)):
            normalized[key] = int(val)
        else:
            normalized[key] = None
    status = normalized.get("incumbent_status")
    if isinstance(status, str):
        status = status.strip().lower()
        mapping = {
            "现任": "incumbent",
            "在任": "incumbent",
            "incumbent": "incumbent",
            "前任": "former",
            "卸任": "former",
            "former": "former",
        }
        normalized["incumbent_status"] = mapping.get(status, status or None)
    else:
        normalized["incumbent_status"] = None
    return normalized


EXTRACT_PROMPT = """你是一个专业的人物资料结构化提取助手。请从以下原始文本中提取人物信息，并以JSON格式返回。

原始文本：
{text}

请提取以下字段（无法确定的字段返回null，置信度低的字段在该字段名后紧跟一个"<字段名>_confidence"键值为"low"）：

【基本信息】
- name: 姓名（中文，若无中文则用原文）
- name_en: 英文姓名
- birth_date: 出生日期（格式：YYYY-MM-DD 或 YYYY年MM月DD日）
- age: 年龄（整数；如果文本只有年龄没有明确出生日期，也尽量提取）
- birth_place: 出生地/籍贯
- gender: 性别（男/女）
- nationality: 国籍/所属国
- ethnicity: 族裔/民族背景（如：汉族、华裔、非裔美国人等；无明确信息则null）

【政治信息】
- current_position: 当前最新职务（完整职称）
- past_positions: 历任重要职务（按时间倒序，每条用换行分隔）
- party: 所属党派
- constituency: 选区/代表地区
- first_elected_year: 首次当选年份（YYYY；无法确认则null）
- reelection_count: 连任次数（整数；若文本仅能判断从未连任则填0）
- incumbent_status: 任职状态（现任/前任）
- term_start: 现任期开始时间（YYYY或YYYY-MM格式）
- term_end: 现任期结束时间（YYYY或YYYY-MM格式，仍在任填"在任"）
- chamber: 所属院/立法机构（如：上议院、下议院、参议院、众议院、全国人大等）
- committee_seats: 所属委员会及担任职务（如有，换行分隔）

【教育背景】
- education: 教育背景完整描述（多段学历按时间顺序）
- education_institution: 最高学历就读院校
- education_degree: 最高学位（如：学士、硕士、博士、法学博士JD、医学博士MD等）
- education_major: 专业/研究方向
- education_year: 最高学历毕业年份（YYYY格式）

【职业履历】
- career_history: 完整从政/职业履历（按时间顺序，含任职机构、职务、时间段）
- pre_political_career: 从政前主要职业经历（律师/商人/军人/学者等）
- organizations: 曾任职的主要机构/组织列表（换行分隔）

【社会关系】
- spouse: 配偶姓名及简要背景（如：张某，律师）
- children: 子女信息（如：3子，长子张某）
- allies: 文中明确提及的重要政治盟友/支持者（逗号分隔，最多5人）
- opponents: 文中明确提及的主要政治对手/反对者（逗号分隔，最多5人）

【标签】
- tags: 关键特征词（5-10个，逗号分隔，如：保守派,财政政策专家,资深议员）

只返回JSON，不要有其他文字。确保JSON格式完全正确可解析。"""

class ExtractRequest(BaseModel):
    text: str
    source_url: Optional[str] = None

@router.post("/")
def extract_person(req: ExtractRequest):
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="文本内容不能为空")
    try:
        raw = chat([{"role": "user", "content": EXTRACT_PROMPT.format(text=req.text[:8000])}], max_tokens=4096)
        extracted = parse_json(raw)
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=422, detail=f"AI返回格式错误：{str(e)}")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"AI服务错误：{str(e)}")

    confidence_issues = [
        k.replace("_confidence", "")
        for k, v in extracted.items()
        if k.endswith("_confidence") and v == "low"
    ]
    clean = normalize_person_payload({k: v for k, v in extracted.items() if not k.endswith("_confidence")})
    if req.source_url:
        clean["source_url"] = req.source_url
    return {"extracted": clean, "confidence_issues": confidence_issues}


OPINION_PROMPT = """你是一名政策主张分析助手。请严格基于人物"{name}"的原始公开材料，完成议题归类与立场摘要生成。

系统议题分类如下：
{topic_tree}

原始材料：
{text}

请输出JSON，格式如下：
{{
  "opinions": [
    {{
      "category_name": "经济与财政类",
      "topic_name": "税收政策",
      "topic": "税收政策",
      "summary": "200字以内，客观转述原文中的明确立场，不得推断，不得加入主观评价",
      "quote_candidates": ["原文片段1", "原文片段2", "原文片段3"]
    }}
  ]
}}

严格要求：
1. 只能依据材料中明确表达的观点进行归类和摘要
2. 优先匹配系统已有议题；若没有合适议题，可放入“自定义议题类”，并给出topic_name
3. summary必须控制在200字以内
4. quote_candidates返回1到3条最能支撑该立场的原文摘录
5. 不得生成、补充或猜测任何来源URL、平台、发布时间
6. 只返回JSON，不要附加解释文字"""

class OpinionExtractRequest(BaseModel):
    person_name: str
    text: str
    topics: list[dict]

@router.post("/opinions")
def extract_opinions(req: OpinionExtractRequest):
    try:
        topic_lines = []
        for category in req.topics:
            topic_names = "、".join(topic.get("name", "") for topic in category.get("topics", []))
            if topic_names:
                topic_lines.append(f"- {category.get('name')}: {topic_names}")
            else:
                topic_lines.append(f"- {category.get('name')}: （可新增自定义子议题）")
        raw = chat([{"role": "user", "content": OPINION_PROMPT.format(
            name=req.person_name,
            topic_tree="\n".join(topic_lines),
            text=req.text[:8000],
        )}], max_tokens=3500)
        return parse_json(raw)
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=422, detail=f"AI返回格式错误：{str(e)}")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"AI服务错误：{str(e)}")


TAGS_PROMPT = """根据以下人物资料，提炼5-10个关键特征标签词（简短词组，用于快速了解此人特点）。

人物资料：
姓名：{name}
职务：{position}
党派：{party}
履历：{career}
政策立场：{opinions}

直接返回JSON格式：{{"tags": ["标签1", "标签2", ...]}}"""

class TagsRequest(BaseModel):
    name: str
    position: Optional[str] = ""
    party: Optional[str] = ""
    career: Optional[str] = ""
    opinions: Optional[str] = ""

@router.post("/tags")
def generate_tags(req: TagsRequest):
    try:
        raw = chat([{"role": "user", "content": TAGS_PROMPT.format(
            name=req.name, position=req.position or "",
            party=req.party or "", career=(req.career or "")[:2000],
            opinions=(req.opinions or "")[:2000]
        )}], max_tokens=300)
        return parse_json(raw)
    except Exception as e:
        raise HTTPException(status_code=422, detail=str(e))


class UrlExtractRequest(BaseModel):
    url: str

@router.post("/from-url")
def extract_from_url(req: UrlExtractRequest):
    import requests as http_req
    from bs4 import BeautifulSoup

    try:
        resp = http_req.get(req.url, timeout=15, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        })
        resp.raise_for_status()
        resp.encoding = resp.apparent_encoding or "utf-8"
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"无法获取URL内容：{str(e)}")

    soup = BeautifulSoup(resp.text, "html.parser")

    # Wikipedia article detection
    article_div = soup.find("div", {"id": "mw-content-text"})
    if article_div:
        for tag in article_div.find_all(["sup", "style"]):
            tag.decompose()
        for cls in ["reflist", "navbox", "toc", "mw-editsection", "infobox"]:
            for tag in article_div.find_all(class_=cls):
                tag.decompose()
        text = article_div.get_text(separator="\n", strip=True)
    else:
        for tag in soup.find_all(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()
        body = soup.find("body")
        text = body.get_text(separator="\n", strip=True) if body else soup.get_text()

    text = re.sub(r'\n{3,}', '\n\n', text).strip()

    if not text.strip():
        raise HTTPException(status_code=400, detail="无法从该URL提取有效文本")

    try:
        raw = chat([{"role": "user", "content": EXTRACT_PROMPT.format(text=text[:8000])}])
        extracted = parse_json(raw)
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=422, detail=f"AI返回格式错误：{str(e)}")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"AI服务错误：{str(e)}")

    confidence_issues = [k.replace("_confidence", "") for k, v in extracted.items() if k.endswith("_confidence") and v == "low"]
    clean = normalize_person_payload({k: v for k, v in extracted.items() if not k.endswith("_confidence")})
    clean["source_url"] = req.url
    return {"extracted": clean, "confidence_issues": confidence_issues}


@router.post("/from-pdf")
async def extract_from_pdf(file: UploadFile = File(...)):
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="请上传 PDF 文件")

    content = await file.read()

    try:
        import pdfplumber
        with pdfplumber.open(io.BytesIO(content)) as pdf:
            pages_text = [page.extract_text() or "" for page in pdf.pages]
            text = "\n\n".join(t for t in pages_text if t.strip())
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"PDF 解析失败：{str(e)}")

    if not text.strip():
        raise HTTPException(status_code=400, detail="PDF 无可提取的文字内容（可能是扫描图片件，需要额外的 OCR 支持）")

    try:
        raw = chat([{"role": "user", "content": EXTRACT_PROMPT.format(text=text[:8000])}])
        extracted = parse_json(raw)
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=422, detail=f"AI返回格式错误：{str(e)}")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"AI服务错误：{str(e)}")

    confidence_issues = [k.replace("_confidence", "") for k, v in extracted.items() if k.endswith("_confidence") and v == "low"]
    clean = normalize_person_payload({k: v for k, v in extracted.items() if not k.endswith("_confidence")})
    return {"extracted": clean, "confidence_issues": confidence_issues}
