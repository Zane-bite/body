from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import Optional
from database import get_db
from models import Person, Relationship

router = APIRouter(prefix="/api/network", tags=["network"])

RELATION_TYPE_META = {
    "colleague": {"label": "同事", "color": "#1D4E89"},
    "ally": {"label": "盟友", "color": "#3B6D11"},
    "opponent": {"label": "对手", "color": "#A32D2D"},
    "donor": {"label": "捐助者", "color": "#8A8577"},
    "mentor_student": {"label": "导师/学生", "color": "#534AB7"},
    "family": {"label": "家庭", "color": "#BA7517"},
}

NODE_TYPE_META = {
    "center": {"label": "中心人物", "color": "#0C2340"},
    "person": {"label": "库内人物", "color": "#1D4E89"},
    "organization": {"label": "机构", "color": "#0F6E56"},
    "region": {"label": "地区", "color": "#993C1D"},
    "external": {"label": "库外人物", "color": "#888780"},
}


def relation_meta(relation_type: Optional[str]) -> dict:
    return RELATION_TYPE_META.get(relation_type or "", {"label": relation_type or "未分类", "color": "#8A8577"})


def resolve_target_person(rel: Relationship, name_index: dict) -> Optional[int]:
    """关系目标若未直接关联库内人物，按姓名精确匹配兜底。"""
    if rel.target_person_id:
        return rel.target_person_id
    if (rel.target_type or "person") != "person":
        return None
    return name_index.get((rel.related_name or "").strip())


@router.get("/{person_id}")
def get_ego_network(
    person_id: int,
    relation_types: Optional[str] = None,
    include_neighbor_links: bool = True,
    include_external: bool = False,
    db: Session = Depends(get_db),
):
    center = db.query(Person).filter(Person.id == person_id).first()
    if not center:
        raise HTTPException(status_code=404, detail="人物不存在")

    selected_types = [item.strip() for item in (relation_types or "").split(",") if item.strip()]

    def apply_type_filter(query):
        if selected_types:
            return query.filter(Relationship.relation_type.in_(selected_types))
        return query

    name_index = {
        (name or "").strip(): pid
        for pid, name in db.query(Person.id, Person.name).all()
        if (name or "").strip()
    }

    outgoing = apply_type_filter(
        db.query(Relationship).filter(Relationship.person_id == person_id)
    ).all()
    incoming = apply_type_filter(
        db.query(Relationship).filter(
            Relationship.target_person_id == person_id,
            Relationship.person_id != person_id,
        )
    ).all()

    persons_cache = {center.id: center}

    def load_person(pid: int) -> Optional[Person]:
        if pid not in persons_cache:
            persons_cache[pid] = db.query(Person).filter(Person.id == pid).first()
        return persons_cache.get(pid)

    nodes = [{
        "id": f"person_{center.id}",
        "person_id": center.id,
        "label": center.name,
        "node_type": "center",
        "title": center.current_position or center.party or "",
        "color": NODE_TYPE_META["center"]["color"],
        "size": 34,
    }]
    node_ids = {f"person_{center.id}"}
    neighbor_person_ids = set()
    edges = []
    edge_keys = set()

    def add_person_node(pid: int):
        node_id = f"person_{pid}"
        if node_id in node_ids:
            return node_id
        person = load_person(pid)
        if not person:
            return None
        nodes.append({
            "id": node_id,
            "person_id": pid,
            "label": person.name,
            "node_type": "person",
            "title": person.current_position or person.party or "",
            "color": NODE_TYPE_META["person"]["color"],
            "size": 26,
        })
        node_ids.add(node_id)
        neighbor_person_ids.add(pid)
        return node_id

    def add_external_node(rel: Relationship):
        node_id = f"ext_{rel.id}"
        if node_id in node_ids:
            return node_id
        target_type = rel.target_type or "person"
        meta = NODE_TYPE_META.get(target_type, NODE_TYPE_META["external"])
        if target_type == "person":
            meta = NODE_TYPE_META["external"]
        nodes.append({
            "id": node_id,
            "person_id": None,
            "label": rel.related_name,
            "node_type": "external" if target_type == "person" else target_type,
            "title": rel.description or "",
            "color": meta["color"],
            "size": 20,
        })
        node_ids.add(node_id)
        return node_id

    def add_edge(rel: Relationship, from_id: str, to_id: str):
        key = (min(from_id, to_id), max(from_id, to_id), rel.relation_type or "")
        if key in edge_keys:
            return
        edge_keys.add(key)
        meta = relation_meta(rel.relation_type)
        confidence = max(0.0, min(1.0, rel.confidence or 0.5))
        edges.append({
            "id": f"rel_{rel.id}",
            "from": from_id,
            "to": to_id,
            "relation_type": rel.relation_type,
            "label": meta["label"],
            "color": meta["color"],
            "confidence": confidence,
            "description": rel.description or "",
            "source_url": rel.source_url or "",
            "review_status": rel.review_status or "confirmed",
            "length": max(90, 260 - int(confidence * 150)),
        })

    center_node_id = f"person_{center.id}"

    for rel in outgoing:
        target_pid = resolve_target_person(rel, name_index)
        if target_pid and target_pid != center.id:
            node_id = add_person_node(target_pid)
            if node_id:
                add_edge(rel, center_node_id, node_id)
        elif include_external and not target_pid:
            node_id = add_external_node(rel)
            add_edge(rel, center_node_id, node_id)

    for rel in incoming:
        node_id = add_person_node(rel.person_id)
        if node_id:
            add_edge(rel, node_id, center_node_id)

    if include_neighbor_links and neighbor_person_ids:
        neighbor_rels = apply_type_filter(
            db.query(Relationship).filter(
                Relationship.person_id.in_(neighbor_person_ids),
                Relationship.person_id != person_id,
            )
        ).all()
        for rel in neighbor_rels:
            target_pid = resolve_target_person(rel, name_index)
            if target_pid and target_pid in neighbor_person_ids and target_pid != rel.person_id:
                add_edge(rel, f"person_{rel.person_id}", f"person_{target_pid}")

    relation_detail = [
        {
            "relation_id": edge["id"],
            "from_label": next(n["label"] for n in nodes if n["id"] == edge["from"]),
            "to_label": next(n["label"] for n in nodes if n["id"] == edge["to"]),
            "relation_type": edge["relation_type"],
            "relation_label": edge["label"],
            "confidence": edge["confidence"],
            "description": edge["description"],
            "source_url": edge["source_url"],
            "review_status": edge["review_status"],
        }
        for edge in edges
    ]

    return {
        "center": {"id": center.id, "name": center.name, "position": center.current_position or ""},
        "nodes": nodes,
        "edges": edges,
        "relations": relation_detail,
        "relation_meta": RELATION_TYPE_META,
        "node_meta": NODE_TYPE_META,
        "stats": {
            "person_count": len(neighbor_person_ids),
            "external_count": sum(1 for n in nodes if n["node_type"] in ("external", "organization", "region")),
            "edge_count": len(edges),
        },
    }
