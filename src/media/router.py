from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.common.schemas import MessageResponse
from src.core.rate_limiting import limiter
from src.db import get_db
from src.enums import MediaActivityType, MediaType, SearchMediaType
from src.models import User
from src.security.jwt_handler import get_current_user
from src.services.tmdb.exceptions import TMDBServiceError

from .schemas import (
    MediaRecommendationsResponse,
    MovieResult,
    SearchAllResponse,
    SearchMovieResponse,
    SearchTvResponse,
    TrendingMovieResponse,
    TrendingTvResponse,
    TvResult,
)
from .service import MediaService

router = APIRouter(prefix="/media", tags=["media"])

media_service = MediaService()


@router.get(
    "/search/{search}",
    response_model=SearchMovieResponse | SearchTvResponse | SearchAllResponse,
    status_code=status.HTTP_200_OK,
)
@limiter.limit("60/minute")
@limiter.limit("5/second")
async def search_media(
    request: Request,
    search: str,
    media_type: SearchMediaType = Query(default=SearchMediaType.all),
    page: int = Query(default=1),
    db: AsyncSession = Depends(get_db),
):
    try:
        client = request.app.state.http_client
        redis_client = request.app.state.redis
        results = await media_service.search(search, media_type, page, client, redis_client, db)
        return results

    except TMDBServiceError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="TMDB service didn't respond",
        )


@router.get(
    "/trending/movie",
    response_model=TrendingMovieResponse,
    status_code=status.HTTP_200_OK,
)
@limiter.limit("60/minute")
@limiter.limit("5/second")
async def trending_movies(
    request: Request, page: int = Query(default=1), db: AsyncSession = Depends(get_db)
):
    try:
        client = request.app.state.http_client
        redis_client = request.app.state.redis
        results = await media_service.trending_movies(page, client, redis_client, db)
        return results
    except TMDBServiceError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="TMDB service didn't respond",
        )


@router.get(
    "/trending/tv", response_model=TrendingTvResponse, status_code=status.HTTP_200_OK
)
@limiter.limit("60/minute")
@limiter.limit("5/second")
async def trending_tv(
    request: Request, page: int = Query(default=1), db: AsyncSession = Depends(get_db)
):
    try:
        client = request.app.state.http_client
        redis_client = request.app.state.redis
        results = await media_service.trending_tv(page, client, redis_client, db)
        return results
    except TMDBServiceError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="TMDB service didn't respond",
        )


@router.get(
    "/{tmdb_id}", response_model=MovieResult | TvResult, status_code=status.HTTP_200_OK
)
@limiter.limit("60/minute")
@limiter.limit("5/second")
async def get_by_id(
    request: Request, tmdb_id: int, media_type: MediaType, db: AsyncSession = Depends(get_db)
):
    try:
        client = request.app.state.http_client
        redis_client = request.app.state.redis
        results = await media_service.get_by_id(tmdb_id, media_type, client, redis_client, db)
        return results
    except TMDBServiceError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="TMDB service didn't respond",
        )
    
@router.get(
    "/recommendations/{tmdb_id}",response_model=MediaRecommendationsResponse,status_code=status.HTTP_200_OK
)
@limiter.limit("60/minute")
@limiter.limit("5/second")
async def get_recommendations_by_id(
    request: Request, tmdb_id: int, media_type: MediaType, page:int=1
):
    try:
        client = request.app.state.http_client
        redis_client = request.app.state.redis
        results = await media_service.get_recommendations_by_id(media_type, tmdb_id, page, redis_client, client)
        return results
    except TMDBServiceError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="TMDB service didn't respond",
        )


@router.post(
    "/{tmdb_id}/activity/{activity}",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
@limiter.limit("60/minute")
@limiter.limit("5/second")
async def set_media_activity(
    request: Request,
    tmdb_id: int,
    media_type: MediaType,
    activity: MediaActivityType,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        client = request.app.state.http_client
        redis_client = request.app.state.redis
        return await media_service.set_media_activity(
            tmdb_id, media_type, activity, db, current_user, client, redis_client
        )
    except TMDBServiceError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="TMDB service didn't respond",
        )
