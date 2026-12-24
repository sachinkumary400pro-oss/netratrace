from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.models import User
from app.db.session import get_db
from app.services.graph_service import build_cytoscape_graph

router = APIRouter(prefix="/api/graph", tags=["Intelligence Network Graph"])


@router.get("")
def get_intelligence_graph(
    search: Optional[str] = Query(default=""),
    types: Optional[str] = Query(default="", description="Comma-separated node types"),
    shared_only: bool = Query(default=False),
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    node_types = [t.strip() for t in (types or "").split(",") if t.strip()]
    return build_cytoscape_graph(
        db,
        search=search or "",
        node_types=node_types,
        shared_only=shared_only,
    )
