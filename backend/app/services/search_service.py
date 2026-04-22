"""Search service — Typesense query builder with Redis caching."""
from app.utils.cache import cached
from app.utils.typesense_sync import get_typesense_client, COLLECTION_NAME


@cached(prefix="search", ttl=120)
async def search_drugs(query: str, limit: int = 20, page: int = 1, filter_by: str | None = None) -> dict:
    """Full-text drug search with typo tolerance and faceting."""
    client = get_typesense_client()
    params = {
        "q": query,
        "query_by": "canonical_name,brand_name,salt_composition,aliases",
        "query_by_weights": "4,3,2,1",
        "prefix": "true,true,false,true",
        "typo_tokens_threshold": 3,
        "num_typos": 2,
        "drop_tokens_threshold": 1,
        "highlight_full_fields": "canonical_name,brand_name",
        "per_page": limit,
        "page": page,
        "facet_by": "dosage_form,manufacturer,is_generic,dpco_scheduled",
        "sort_by": "_text_match:desc,lowest_price:asc",
    }
    if filter_by:
        params["filter_by"] = filter_by
    result = client.collections[COLLECTION_NAME].documents.search(params)
    return {
        "results": [_format_hit(h) for h in result.get("hits", [])],
        "total": result.get("found", 0),
        "page": page,
        "facets": result.get("facet_counts"),
    }


@cached(prefix="autocomplete", ttl=300)
async def autocomplete_drugs(prefix: str) -> dict:
    """Lightweight autocomplete suggestions."""
    client = get_typesense_client()
    result = client.collections[COLLECTION_NAME].documents.search({
        "q": prefix,
        "query_by": "canonical_name,brand_name,aliases",
        "prefix": "true,true,true",
        "num_typos": 1,
        "per_page": 8,
        "include_fields": "canonical_name,brand_name,dosage_form,strength,id",
        "highlight_full_fields": "canonical_name,brand_name",
    })
    return {
        "suggestions": [
            {
                "id": h["document"]["id"],
                "name": h["document"].get("canonical_name", ""),
                "brand": h["document"].get("brand_name"),
                "dosage_form": h["document"].get("dosage_form"),
                "strength": h["document"].get("strength"),
                "highlight": h.get("highlights", [{}])[0].get("snippet", "") if h.get("highlights") else "",
            }
            for h in result.get("hits", [])
        ]
    }


def _format_hit(hit: dict) -> dict:
    doc = hit.get("document", {})
    return {
        "id": doc.get("id"),
        "canonical_name": doc.get("canonical_name"),
        "brand_name": doc.get("brand_name"),
        "salt_composition": doc.get("salt_composition"),
        "dosage_form": doc.get("dosage_form"),
        "strength": doc.get("strength"),
        "manufacturer": doc.get("manufacturer"),
        "is_generic": doc.get("is_generic"),
        "dpco_scheduled": doc.get("dpco_scheduled"),
        "lowest_price": doc.get("lowest_price"),
        "highlight": hit.get("highlights"),
    }
