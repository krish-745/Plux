"""Read-only generic guide catalogue for the to-do experience."""
from fastapi import APIRouter, HTTPException

from support_data.loader import load_howtos

router = APIRouter(prefix="/api/howtos", tags=["howtos"])


@router.get("")
def list_howtos():
    return load_howtos()


@router.get("/{guide_id}")
def get_howto(guide_id: str):
    for guide in load_howtos():
        if guide["id"] == guide_id:
            return guide
    raise HTTPException(status_code=404, detail="Guide not found")
