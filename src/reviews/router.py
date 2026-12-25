from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.rate_limiting import limiter
from src.db import get_db
from src.enums import (
    MediaType,
    Rating,
    SortComments,
    SortMyReviews,
    SortOrder,
    SortReviews,
    VoteType,
)
from src.models import User
from src.security.jwt_handler import (
    get_current_user_optional,
    get_current_verified_user,
)
from src.services.review_summary_service.service import get_tmdb_reviews_summary
from src.services.tmdb.exceptions import TMDBServiceError

from .schemas import (
    CommentResponse,
    CreateComment,
    CreateReviewRequest,
    NewCommentResponse,
    PaginatedCommentResponse,
    PaginatedReviewResponse,
    PaginatedUserReviewResponse,
    ReviewResponse,
    ReviewSummaryResponse,
    UpdateCommentRequest,
    UpdateReviewRequest,
    UserReviewResponse,
    VoteResponse,
)
from .service import ReviewService

router = APIRouter(prefix="/reviews", tags=["reviews"])


review_service = ReviewService()


@router.post("", response_model=UserReviewResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("30/minute")
@limiter.limit("3/second")
async def add_review(
    request: Request,
    data: CreateReviewRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_verified_user),
):
    try:
        client = request.app.state.http_client
        redis_client = request.app.state.redis
        return await review_service.add_review(
            data.tmdb_id,
            data.media_type,
            data.rating,
            data.content,
            db,
            current_user,
            client,
            redis_client
        )

    except TMDBServiceError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="TMDB service didn't respond.",
        )


@router.post(
    "/{review_id}/comments",
    response_model=NewCommentResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit("30/minute")
@limiter.limit("3/second")
async def comment(
    request: Request,
    review_id: int,
    comment: CreateComment,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_verified_user),
):

    return await review_service.comment(review_id, comment.content, db, current_user)


@router.put(
    "/{review_id}/vote", response_model=VoteResponse, status_code=status.HTTP_200_OK
)
@limiter.limit("30/minute")
@limiter.limit("3/second")
async def vote(
    request: Request,
    review_id: int,
    vote_type: VoteType,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_verified_user),
):

    return await review_service.vote(review_id, vote_type, db, current_user)


@router.get(
    "/media/{tmdb_id}",
    response_model=PaginatedReviewResponse,
    status_code=status.HTTP_200_OK,
)
@limiter.limit("120/minute")
@limiter.limit("10/second")
async def get_media_reviews_by_tmdb_id(
    request: Request,
    tmdb_id: int,
    media_type: MediaType,
    search: str | None = Query(default=None),
    author: str | None = Query(default=None),
    rating: Rating | None = Query(default=None, ge=1, le=5),
    sort_by: SortReviews = Query(default=SortReviews.created_at),
    sort_order: SortOrder = Query(default=SortOrder.desc),
    limit: int | None = Query(default=20, ge=1, le=100),
    page: int | None = Query(default=1, ge=1),
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional)
):
    try:
        client = request.app.state.http_client
        redis_client = request.app.state.redis
        return await review_service.get_reviews(
            tmdb_id,
            media_type,
            search,
            author,
            rating,
            sort_by,
            sort_order,
            limit,
            page,
            db,
            current_user,
            client,
            redis_client
        )
    except TMDBServiceError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="TMDB service didn't respond.",
        )

@router.get(
    "/tmdb_reviews/summary",
    response_model=ReviewSummaryResponse,
    status_code=status.HTTP_200_OK,
)
@limiter.limit("10/minute")
@limiter.limit("3/second")
async def get_tmdb_review_summary(
    request: Request,
    tmdb_id: int,
    media_type: MediaType,
):
    try:
        client = request.app.state.http_client
        redis_client = request.app.state.redis
        return await get_tmdb_reviews_summary(
            tmdb_id,
            media_type,
            client,
            redis_client,
        )
    except TMDBServiceError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="TMDB service didn't respond.",
        )


@router.get(
    "/me", response_model=PaginatedUserReviewResponse, status_code=status.HTTP_200_OK
)
@limiter.limit("120/minute")
@limiter.limit("10/second")
async def get_my_reviews(
    request: Request,
    search: str | None = Query(default=None),
    rating: Rating | None = Query(default=None, ge=1, le=5),
    sort_by: SortMyReviews = Query(default=SortMyReviews.created_at),
    sort_order: SortOrder = Query(default=SortOrder.desc),
    limit: int | None = Query(default=20, ge=1, le=100),
    page: int | None = Query(default=1, ge=1),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_verified_user),
):
    return await review_service.get_user_reviews(
       current_user.id, search, rating, sort_by, sort_order, limit, page, db, current_user
    )
@router.get(
    "/user/{user_id}", response_model=PaginatedUserReviewResponse, status_code=status.HTTP_200_OK
)
@limiter.limit("120/minute")
@limiter.limit("10/second")
async def get_user_reviews(
    request: Request,
    user_id: int,
    search: str | None = Query(default=None),
    rating: Rating | None = Query(default=None, ge=1, le=5),
    sort_by: SortMyReviews = Query(default=SortMyReviews.created_at),
    sort_order: SortOrder = Query(default=SortOrder.desc),
    limit: int | None = Query(default=20, ge=1, le=100),
    page: int | None = Query(default=1, ge=1),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_verified_user),
):
    return await review_service.get_user_reviews(
       user_id, search, rating, sort_by, sort_order, limit, page, db, current_user
    )


@router.get(
    "/{review_id}", response_model=ReviewResponse, status_code=status.HTTP_200_OK
)
@limiter.limit("120/minute")
@limiter.limit("10/second")
async def get_review(
    request: Request,
    review_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional),
):
    return await review_service.get_review_by_id(review_id, db, current_user)


@router.get(
    "/{review_id}/comments",
    response_model=PaginatedCommentResponse,
    status_code=status.HTTP_200_OK,
)
@limiter.limit("120/minute")
@limiter.limit("10/second")
async def get_comments(
    request: Request,
    review_id: int,
    search: str | None = Query(default=None),
    sort_by: SortComments = Query(default=SortComments.created_at),
    order: SortOrder = Query(default=SortOrder.desc),
    limit: int | None = Query(default=20, ge=1, le=100),
    page: int | None = Query(default=1, ge=1),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_verified_user),
):
    return await review_service.get_comments(
        review_id, search, sort_by, order, limit, page, db, current_user
    )


@router.patch(
    "/{review_id}", response_model=UserReviewResponse, status_code=status.HTTP_200_OK
)
@limiter.limit("120/minute")
@limiter.limit("10/second")
async def edit_review(
    request: Request,
    review_id: int,
    update: UpdateReviewRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_verified_user),
):
    return await review_service.edit_review(review_id, update, db, current_user)


@router.patch(
    "/{comment_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_200_OK,
)
@limiter.limit("120/minute")
@limiter.limit("10/second")
async def edit_comment(
    request: Request,
    comment_id: int,
    update: UpdateCommentRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_verified_user),
):
    return await review_service.edit_comment(comment_id, update, db, current_user)


@router.delete("/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit("120/minute")
@limiter.limit("10/second")
async def delete_review(
    request: Request,
    review_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_verified_user),
):
    return await review_service.delete_review(review_id, db, current_user)


@router.delete("/{comment_id}/comments", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit("120/minute")
@limiter.limit("10/second")
async def delete_comment(
    request: Request,
    comment_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_verified_user),
):
    return await review_service.delete_comment(comment_id, db, current_user)
