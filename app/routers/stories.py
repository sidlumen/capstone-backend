import json
import os
import uuid
from datetime import datetime, timezone

import anthropic
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Character, Story
from ..schemas import (
    PlotRequest,
    PlotResponse,
    RelationshipEdge,
    RelationshipNode,
    RelationshipRequest,
    RelationshipResponse,
    StoryResponse,
)

router = APIRouter(prefix="/api", tags=["stories"])

ROLE_COLORS = {
    "protagonist": "#22c55e",
    "antagonist": "#ef4444",
    "supporting": "#3b82f6",
    "mentor": "#f59e0b",
    "sidekick": "#a855f7",
}


def _get_client() -> anthropic.Anthropic:
    return anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY", ""))


@router.post("/generate-plot", response_model=PlotResponse)
def generate_plot(data: PlotRequest, db: Session = Depends(get_db)):
    character_names = data.characters
    characters_text = (
        f"The story should feature these characters: {', '.join(character_names)}."
        if character_names
        else ""
    )

    prompt = f"""Generate an original story plot with the following details:
Genre: {data.genre}
{characters_text}

Respond with ONLY valid JSON in this exact format (no markdown, no code fences):
{{
  "title": "Story Title",
  "genre": "{data.genre.capitalize()}",
  "synopsis": "A 2-3 sentence synopsis",
  "acts": [
    {{"name": "Act 1: Setup", "description": "Description of act 1"}},
    {{"name": "Act 2: Confrontation", "description": "Description of act 2"}},
    {{"name": "Act 3: Resolution", "description": "Description of act 3"}}
  ],
  "themes": ["theme1", "theme2", "theme3"]
}}"""

    client = _get_client()
    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = message.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1].rsplit("```", 1)[0].strip()
    result = json.loads(raw)

    story = Story(
        id=uuid.uuid4(),
        title=result["title"],
        genre=result["genre"],
        synopsis=result["synopsis"],
        acts=json.dumps(result["acts"]),
        themes=result["themes"],
    )

    if character_names:
        db_chars = (
            db.query(Character).filter(Character.name.in_(character_names)).all()
        )
        story.characters = db_chars

    db.add(story)
    db.commit()

    return PlotResponse(**result)


@router.get("/stories", response_model=list[StoryResponse])
def list_stories(db: Session = Depends(get_db)):
    stories = db.query(Story).order_by(Story.created_at.desc()).all()
    return [
        StoryResponse(
            id=str(s.id),
            title=s.title,
            genre=s.genre,
            synopsis=s.synopsis,
            acts=json.loads(s.acts) if s.acts else [],
            themes=s.themes or [],
            createdAt=s.created_at.isoformat(),
        )
        for s in stories
    ]


@router.post("/analyze-relationships", response_model=RelationshipResponse, response_model_by_alias=True)
def analyze_relationships(data: RelationshipRequest, db: Session = Depends(get_db)):
    if data.characterIds:
        selected = (
            db.query(Character).filter(Character.id.in_(data.characterIds)).all()
        )
    else:
        selected = db.query(Character).all()

    if len(selected) < 2:
        raise HTTPException(
            status_code=400,
            detail="At least 2 characters are needed to generate relationships",
        )

    characters_desc = "\n".join(
        f"- {c.name} (Role: {c.role}, Age: {c.age}): {c.description}. "
        f"Backstory: {c.backstory}. Traits: {', '.join(c.traits or [])}"
        for c in selected
    )

    char_names = [c.name for c in selected]
    pairs = []
    for i in range(len(char_names)):
        for j in range(i + 1, len(char_names)):
            pairs.append(f'["{char_names[i]}", "{char_names[j]}"]')
    pairs_json = ", ".join(pairs)

    prompt = f"""Analyze the relationships between these story characters:

{characters_desc}

For each pair, determine their relationship type and a label describing it.

Respond with ONLY valid JSON in this exact format (no markdown, no code fences):
{{
  "relationships": [
    {{"pair": {pairs[0] if pairs else '["A", "B"]'}, "type": "ally|enemy|family|romantic|neutral", "label": "verb describing relationship"}}
  ],
  "summary": "A 2-3 sentence analysis of the overall relationship dynamics"
}}

Character pairs to analyze: [{pairs_json}]
Valid types: ally, enemy, family, romantic, neutral
Labels should be short verbs like: trusts, opposes, mentors, loves, protects, betrayed, rivals"""

    client = _get_client()
    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = message.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1].rsplit("```", 1)[0].strip()
    result = json.loads(raw)

    char_map = {c.name: c for c in selected}
    nodes = [
        RelationshipNode(
            id=str(c.id),
            name=c.name,
            role=c.role,
            color=ROLE_COLORS.get(c.role, "#6b7280"),
        )
        for c in selected
    ]

    edges = []
    for rel in result.get("relationships", []):
        pair = rel["pair"]
        from_char = char_map.get(pair[0])
        to_char = char_map.get(pair[1])
        if from_char and to_char:
            edges.append(
                RelationshipEdge(
                    from_id=str(from_char.id),
                    to_id=str(to_char.id),
                    label=rel["label"],
                    type=rel["type"],
                )
            )

    return RelationshipResponse(
        nodes=nodes,
        edges=edges,
        summary=result.get("summary", ""),
    )
