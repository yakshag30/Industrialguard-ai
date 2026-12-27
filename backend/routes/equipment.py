from fastapi import APIRouter
from models import Equipment

router = APIRouter(prefix="/api", tags=["equipment"])


@router.get("/equipment", tags=["equipment"])
def list_equipment():
    """List all equipment records."""
    from database import SessionLocal
    db = SessionLocal()
    equipment = db.query(Equipment).all()
    db.close()
    return {"equipment": [{"equipment_id": e.equipment_id,
                          "equipment_name": e.equipment_name,
                          "equipment_type": e.equipment_type,
                          "operating_status": e.operating_status,
                          "created_at": str(e.created_at),
                          "updated_at": str(e.updated_at)} for e in equipment]}