"""Building and Equipment REST endpoints."""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.entities import Building, Equipment
from app.schemas.schemas import BuildingCreate, BuildingOut, BuildingUpdate, EquipmentCreate, EquipmentOut


router = APIRouter(tags=["Buildings & Equipment"])


@router.get("/buildings", response_model=List[BuildingOut])
def list_buildings(db: Session = Depends(get_db)):
    return db.query(Building).order_by(Building.id.asc()).all()


@router.post("/buildings", response_model=BuildingOut, status_code=status.HTTP_201_CREATED)
def create_building(payload: BuildingCreate, db: Session = Depends(get_db)):
    bldg = Building(**payload.model_dump())
    db.add(bldg)
    db.commit()
    db.refresh(bldg)
    return bldg


@router.get("/buildings/{building_id}", response_model=BuildingOut)
def get_building(building_id: int, db: Session = Depends(get_db)):
    bldg = db.query(Building).filter(Building.id == building_id).first()
    if not bldg:
        raise HTTPException(status_code=404, detail="Building not found.")
    return bldg


@router.put("/buildings/{building_id}", response_model=BuildingOut)
def update_building(building_id: int, payload: BuildingUpdate, db: Session = Depends(get_db)):
    bldg = db.query(Building).filter(Building.id == building_id).first()
    if not bldg:
        raise HTTPException(status_code=404, detail="Building not found.")

    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(bldg, k, v)

    total_w = round(bldg.weight_electricity + bldg.weight_water + bldg.weight_equipment, 4)
    if abs(total_w - 1.0) > 0.01:
        raise HTTPException(status_code=400, detail="Efficiency weights must sum to 1.0 (100%).")
    if bldg.operating_end_hour <= bldg.operating_start_hour:
        raise HTTPException(status_code=400, detail="operating_end_hour must exceed operating_start_hour.")

    db.commit()
    db.refresh(bldg)
    return bldg


@router.get("/equipment", response_model=List[EquipmentOut])
def list_equipment(building_id: Optional[int] = None, db: Session = Depends(get_db)):
    q = db.query(Equipment)
    if building_id is not None:
        q = q.filter(Equipment.building_id == building_id)
    return q.order_by(Equipment.id.asc()).all()


@router.post("/equipment", response_model=EquipmentOut, status_code=status.HTTP_201_CREATED)
def add_equipment(payload: EquipmentCreate, db: Session = Depends(get_db)):
    bldg = db.query(Building).filter(Building.id == payload.building_id).first()
    if not bldg:
        raise HTTPException(status_code=404, detail="Building not found.")
    item = Equipment(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item
