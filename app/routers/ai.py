import os

import anthropic
from fastapi import APIRouter

from ..schemas import CoWriteRequest, CoWriteResponse

router = APIRouter(prefix="/api", tags=["ai"])


@router.post("/co-write", response_model=CoWriteResponse)
def co_write(data: CoWriteRequest):
    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY", ""))

    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        system=(
            "You are a creative writing co-author. Help the user craft compelling "
            "scenes, dialogue, descriptions, and story ideas. Respond with rich, "
            "literary prose. Keep responses focused and under 200 words unless "
            "the user asks for more."
        ),
        messages=[{"role": "user", "content": data.message}],
    )

    return CoWriteResponse(reply=message.content[0].text)
