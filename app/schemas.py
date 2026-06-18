from pydantic import BaseModel, Field


class CharacterCreate(BaseModel):
    name: str
    role: str = "supporting"
    age: int = 25
    description: str = ""
    backstory: str = ""
    traits: list[str] = []


class CharacterUpdate(BaseModel):
    name: str | None = None
    role: str | None = None
    age: int | None = None
    description: str | None = None
    backstory: str | None = None
    traits: list[str] | None = None


class CharacterResponse(BaseModel):
    id: str
    name: str
    role: str
    age: int
    description: str
    backstory: str
    traits: list[str]
    imageUrl: str | None = None
    createdAt: str
    updatedAt: str


class PlotRequest(BaseModel):
    genre: str = "fantasy"
    characters: list[str] = []


class PlotResponse(BaseModel):
    title: str
    genre: str
    synopsis: str
    acts: list[dict]
    themes: list[str]


class StoryResponse(PlotResponse):
    id: str
    createdAt: str


class CoWriteRequest(BaseModel):
    message: str


class CoWriteResponse(BaseModel):
    reply: str


class RelationshipRequest(BaseModel):
    characterIds: list[str] = []


class RelationshipNode(BaseModel):
    id: str
    name: str
    role: str
    color: str


class RelationshipEdge(BaseModel):
    model_config = {"populate_by_name": True}

    from_id: str = Field(serialization_alias="from")
    to_id: str = Field(serialization_alias="to")
    label: str
    type: str


class RelationshipResponse(BaseModel):
    nodes: list[RelationshipNode]
    edges: list[RelationshipEdge]
    summary: str
