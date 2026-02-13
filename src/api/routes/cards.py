from fastapi import APIRouter, HTTPException, Request

from src.models.schemas import CardMetadata
from src.services.vector_store import VectorStore

router = APIRouter()


@router.get("/cards", response_model=list[CardMetadata])
async def list_cards(req: Request) -> list[CardMetadata]:
    vector_store: VectorStore = req.app.state.vector_store
    return await vector_store.get_cards()


@router.get("/cards/{card_id}", response_model=CardMetadata)
async def get_card(card_id: str, req: Request) -> CardMetadata:
    vector_store: VectorStore = req.app.state.vector_store
    cards = await vector_store.get_cards()
    for card in cards:
        if card.card_id == card_id:
            return card
    raise HTTPException(status_code=404, detail=f"Card '{card_id}' not found")
