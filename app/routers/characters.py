import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Character
from ..schemas import CharacterCreate, CharacterResponse, CharacterUpdate

router = APIRouter(prefix="/api/characters", tags=["characters"])


def _to_response(c: Character) -> CharacterResponse:
    return CharacterResponse(
        id=str(c.id),
        name=c.name,
        role=c.role,
        age=c.age,
        description=c.description or "",
        backstory=c.backstory or "",
        traits=c.traits or [],
        imageUrl=c.image_url,
        createdAt=c.created_at.isoformat(),
        updatedAt=c.updated_at.isoformat(),
    )


@router.get("", response_model=list[CharacterResponse])
def list_characters(db: Session = Depends(get_db)):
    characters = db.query(Character).order_by(Character.created_at).all()
    return [_to_response(c) for c in characters]


@router.post("", response_model=CharacterResponse, status_code=201)
def create_character(data: CharacterCreate, db: Session = Depends(get_db)):
    character = Character(
        id=uuid.uuid4(),
        name=data.name,
        role=data.role,
        age=data.age,
        description=data.description,
        backstory=data.backstory,
        traits=data.traits,
    )
    db.add(character)
    db.commit()
    db.refresh(character)
    return _to_response(character)


@router.get("/{character_id}", response_model=CharacterResponse)
def get_character(character_id: str, db: Session = Depends(get_db)):
    character = db.query(Character).filter(Character.id == character_id).first()
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")
    return _to_response(character)


@router.put("/{character_id}", response_model=CharacterResponse)
def update_character(
    character_id: str, data: CharacterUpdate, db: Session = Depends(get_db)
):
    character = db.query(Character).filter(Character.id == character_id).first()
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(character, key, value)
    character.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(character)
    return _to_response(character)


@router.delete("/{character_id}")
def delete_character(character_id: str, db: Session = Depends(get_db)):
    character = db.query(Character).filter(Character.id == character_id).first()
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")
    db.delete(character)
    db.commit()
    return {"success": True}
