"""Search API endpoints."""
from fastapi import APIRouter, Query

from app.services.search_service import search_drugs, autocomplete_drugs

router = APIRouter(prefix="/api/v1", tags=["search"])


@router.get("/search")
async def search(
    q: str = Query(..., min_length=1, description="Search query"),
    limit: int = Query(20, le=50, description="Results per page"),
    page: int = Query(1, ge=1, description="Page number"),
    generic: bool | None = Query(None, description="Filter generic only"),
    dosage_form: str | None = Query(None, description="Filter by dosage form"),
):
    """Full-text drug search with typo tolerance."""
    filters = []
    if generic is not None:
        filters.append(f"is_generic:={str(generic).lower()}")
    if dosage_form:
        filters.append(f"dosage_form:={dosage_form}")
    filter_by = " && ".join(filters) if filters else None
    return await search_drugs(q, limit, page, filter_by)


@router.get("/search/autocomplete")
async def autocomplete(
    q: str = Query(..., min_length=1, description="Autocomplete prefix"),
):
    """Typeahead suggestions for drug search."""
    return await autocomplete_drugs(q)
