"""CRUD endpoints for persisted interactions, HCPs, and materials."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.models import HCP, Interaction, Material
from app.db.session import get_db
from app.schemas import HCPOut, InteractionCreate, InteractionOut, MaterialOut

router = APIRouter()


@router.get("/interactions", response_model=list[InteractionOut])
def list_interactions(db: Session = Depends(get_db)):
    return db.query(Interaction).order_by(Interaction.id.desc()).all()


@router.post("/interactions", response_model=InteractionOut, status_code=201)
def create_interaction(payload: InteractionCreate, db: Session = Depends(get_db)):
    data = payload.model_dump(exclude_none=False, exclude={"ai_suggested_follow_ups"})
    interaction = Interaction(**data)
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


@router.get("/interactions/{interaction_id}", response_model=InteractionOut)
def get_interaction(interaction_id: int, db: Session = Depends(get_db)):
    interaction = db.query(Interaction).get(interaction_id)
    if not interaction:
        raise HTTPException(404, "Interaction not found")
    return interaction


@router.get("/hcps", response_model=list[HCPOut])
def list_hcps(q: str | None = None, db: Session = Depends(get_db)):
    query = db.query(HCP)
    if q:
        query = query.filter(HCP.name.ilike(f"%{q}%"))
    return query.order_by(HCP.name).all()


@router.get("/materials", response_model=list[MaterialOut])
def list_materials(q: str | None = None, db: Session = Depends(get_db)):
    query = db.query(Material)
    if q:
        query = query.filter(Material.name.ilike(f"%{q}%"))
    return query.order_by(Material.name).all()
