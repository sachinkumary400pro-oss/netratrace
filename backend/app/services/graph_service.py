"""Intelligence Network Graph builder and Cytoscape.js exporter.

Important ethical safeguard: shared identifiers indicate investigative
leads/correlations ONLY, never automatic identification of individuals as criminals.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any
from urllib.parse import urlparse
from sqlalchemy.orm import Session

from app.db.models import Complaint, Indicator, RelationshipEdge


NODE_COLORS = {
    "complaint": "#38BDF8",
    "phone": "#F59E0B",
    "upi": "#EF4444",
    "url": "#8B5CF6",
    "domain": "#EC4899",
    "email": "#10B981",
    "social_handle": "#22D3EE",
    "transaction_ref": "#64748B",
    "ifsc": "#94A3B8",
}

RELATION_MAP = {
    "phone": "contains_phone",
    "upi": "contains_upi",
    "url": "references_url",
    "domain": "references_domain",
    "email": "contains_email",
    "social_handle": "mentions_handle",
    "transaction_ref": "contains_txn_ref",
    "ifsc": "references_ifsc",
}


def sync_complaint_relationships(db: Session, complaint: Complaint) -> int:
    """Create/refresh relationship edges for a single complaint and its indicators."""
    db.query(RelationshipEdge).filter(RelationshipEdge.complaint_id == complaint.id).delete()
    db.flush()
    c_node = f"complaint:{complaint.id}"
    c_label = f"{complaint.case_number}"

    indicators = db.query(Indicator).filter(Indicator.complaint_id == complaint.id).all()
    created = 0
    seen_pairs: set[tuple[str, str, str]] = {
        (r.source_node_id, r.target_node_id, r.relation_type)
        for r in db.query(
            RelationshipEdge.source_node_id,
            RelationshipEdge.target_node_id,
            RelationshipEdge.relation_type,
        ).all()
    }

    def add_edge(src_id, src_t, src_lbl, dst_id, dst_t, dst_lbl, rel_type, meta=None):
        nonlocal created
        key = (src_id, dst_id, rel_type)
        if key in seen_pairs:
            return
        seen_pairs.add(key)
        db.add(RelationshipEdge(
            source_node_id=src_id,
            source_type=src_t,
            source_label=src_lbl[:250],
            target_node_id=dst_id,
            target_type=dst_t,
            target_label=dst_lbl[:250],
            relation_type=rel_type,
            complaint_id=complaint.id,
            extra_metadata=meta or {},
        ))
        created += 1

    for ind in indicators:
        t = ind.indicator_type
        norm = ind.normalized_value
        ind_node = f"{t}:{norm}"
        rel = RELATION_MAP.get(t, "contains_indicator")
        add_edge(
            c_node, "complaint", c_label,
            ind_node, t, ind.value[:120],
            rel,
            {"case_number": complaint.case_number, "risk_level": complaint.risk_level, "suspicious": ind.is_suspicious},
        )
        if t == "url":
            host = (urlparse(norm).hostname or "").lower()
            if host:
                add_edge(
                    ind_node, "url", ind.value[:120],
                    f"domain:{host}", "domain", host,
                    "hosted_on_domain",
                    {"case_number": complaint.case_number},
                )

    db.commit()
    return created


def find_related_complaints(db: Session, complaint_id: int) -> list[dict[str, Any]]:
    my_inds = db.query(Indicator).filter(Indicator.complaint_id == complaint_id).all()
    if not my_inds:
        return []
    keys = [(i.indicator_type, i.normalized_value) for i in my_inds]
    other_inds = (
        db.query(Indicator)
        .filter(Indicator.complaint_id != complaint_id)
        .all()
    )
    key_set = set(keys)
    by_complaint: dict[int, list[dict[str, str]]] = defaultdict(list)
    for oi in other_inds:
        if (oi.indicator_type, oi.normalized_value) in key_set:
            by_complaint[oi.complaint_id].append({
                "indicator_type": oi.indicator_type,
                "value": oi.value,
                "normalized_value": oi.normalized_value,
            })

    if not by_complaint:
        return []

    comps = db.query(Complaint).filter(Complaint.id.in_(list(by_complaint.keys()))).all()
    result = []
    for c in comps:
        result.append({
            "complaint_id": c.id,
            "case_number": c.case_number,
            "title": c.title,
            "risk_level": c.risk_level,
            "risk_score": c.risk_score,
            "district": c.district,
            "shared_indicators": by_complaint[c.id],
        })
    result.sort(key=lambda x: len(x["shared_indicators"]), reverse=True)
    return result


def build_cytoscape_graph(
    db: Session,
    search: str = "",
    node_types: list[str] | None = None,
    shared_only: bool = False,
) -> dict[str, Any]:
    edges = db.query(RelationshipEdge).all()
    complaints_map = {c.id: c for c in db.query(Complaint).all()}

    nodes: dict[str, dict[str, Any]] = {}
    degree: dict[str, int] = defaultdict(int)
    complaint_links: dict[str, set[int]] = defaultdict(set)

    for e in edges:
        if e.source_node_id not in nodes:
            meta: dict[str, Any] = {}
            if e.source_type == "complaint" and e.complaint_id in complaints_map:
                c = complaints_map[e.complaint_id]
                meta = {
                    "title": c.title,
                    "district": c.district,
                    "risk_level": c.risk_level,
                    "risk_score": c.risk_score,
                    "category": c.category,
                    "status": c.status,
                    "is_simulated": c.is_simulated,
                }
            nodes[e.source_node_id] = {
                "id": e.source_node_id,
                "type": e.source_type,
                "label": e.source_label,
                "color": NODE_COLORS.get(e.source_type, "#38BDF8"),
                "meta": meta,
            }
        if e.target_node_id not in nodes:
            nodes[e.target_node_id] = {
                "id": e.target_node_id,
                "type": e.target_type,
                "label": e.target_label,
                "color": NODE_COLORS.get(e.target_type, "#94A3B8"),
                "meta": e.extra_metadata or {},
            }
        degree[e.source_node_id] += 1
        degree[e.target_node_id] += 1
        if e.complaint_id is not None:
            complaint_links[e.source_node_id].add(e.complaint_id)
            complaint_links[e.target_node_id].add(e.complaint_id)

    shared_node_ids = {
        nid for nid, n in nodes.items()
        if n["type"] != "complaint" and len(complaint_links[nid]) >= 2
    }

    q = search.strip().lower()
    allowed_types = set(t.strip() for t in (node_types or []) if t.strip())

    filtered_edge_list = []
    included_nodes: set[str] = set()

    for e in edges:
        src = nodes[e.source_node_id]
        dst = nodes[e.target_node_id]
        if allowed_types and (src["type"] not in allowed_types or dst["type"] not in allowed_types):
            continue
        if shared_only and not (e.source_node_id in shared_node_ids or e.target_node_id in shared_node_ids):
            continue
        if q and not (
            q in src["label"].lower()
            or q in dst["label"].lower()
            or q in str(src["meta"].get("title", "")).lower()
            or q in e.relation_type.lower()
        ):
            continue
        filtered_edge_list.append({
            "data": {
                "id": f"e{e.id}",
                "source": e.source_node_id,
                "target": e.target_node_id,
                "relation": e.relation_type,
                "is_shared": (e.source_node_id in shared_node_ids or e.target_node_id in shared_node_ids),
            }
        })
        included_nodes.add(e.source_node_id)
        included_nodes.add(e.target_node_id)

    # Also ensure matching standalone nodes show if empty edge filter
    if not included_nodes and not q and not shared_only:
        for nid in nodes:
            if not allowed_types or nodes[nid]["type"] in allowed_types:
                included_nodes.add(nid)

    cy_nodes = []
    for nid in included_nodes:
        n = nodes[nid]
        is_shared = nid in shared_node_ids
        comp_refs = sorted(
            [complaints_map[cid].case_number for cid in complaint_links[nid] if cid in complaints_map]
        )
        cy_nodes.append({
            "data": {
                "id": nid,
                "label": n["label"],
                "type": n["type"],
                "color": "#EF4444" if is_shared else n["color"],
                "degree": degree[nid],
                "is_shared": is_shared,
                "complaint_refs": comp_refs,
                "meta": n["meta"],
            }
        })

    return {
        "nodes": cy_nodes,
        "edges": filtered_edge_list,
        "stats": {
            "total_nodes": len(cy_nodes),
            "total_edges": len(filtered_edge_list),
            "shared_indicators": len([nid for nid in included_nodes if nid in shared_node_ids]),
            "complaint_nodes": len([nid for nid in included_nodes if nodes[nid]["type"] == "complaint"]),
        },
        "disclaimer": (
            "Shared digital indicators represent investigative correlations only. "
            "Do not treat graph links as automatic proof of individual guilt or criminal attribution."
        ),
    }
