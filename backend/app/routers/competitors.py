from fastapi import APIRouter
from app.schemas import (
    CompetitorSuggestRequest,
    CompetitorSuggestion,
    ValidateUrlRequest,
    ValidateUrlResponse,
)
from app.services.url_validator import suggest_official_url, validate_url

router = APIRouter(prefix="/api/competitors", tags=["competitors"])


@router.post("/suggest", response_model=list[CompetitorSuggestion])
def suggest_competitors(payload: CompetitorSuggestRequest):
    """Suggest official websites for competitor names and validate them."""
    return [suggest_official_url(name) for name in payload.names]


@router.post("/validate-url", response_model=ValidateUrlResponse)
def validate_competitor_url(payload: ValidateUrlRequest):
    """Validate and normalize a competitor website URL."""
    valid, norm, domain, err = validate_url(payload.url)
    return ValidateUrlResponse(
        url=payload.url,
        normalized_url=norm,
        domain=domain,
        is_valid=valid,
        error=err,
    )
