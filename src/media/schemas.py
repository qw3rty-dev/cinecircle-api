from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict


class MovieCard(BaseModel):
    tmdb_id: int
    media_type: Literal["movie"]
    poster_path: str | None
    title: str
    release_date: date | None
    model_config = ConfigDict(from_attributes=True)

class MovieResult(MovieCard):
    genres: list
    overview: str | None


class TvCard(BaseModel):
    tmdb_id: int
    media_type: Literal["tv"]
    poster_path: str | None
    name: str
    first_air_date: date | None
    model_config = ConfigDict(from_attributes=True)


class TvResult(TvCard):
    genres: list
    overview: str | None


class SearchMovieResponse(BaseModel):
    query: str
    page: int
    total_pages: int
    total_results: int
    results: list[MovieCard]
    model_config = ConfigDict(from_attributes=True)


class SearchTvResponse(BaseModel):
    query: str
    page: int
    total_pages: int
    total_results: int
    results: list[TvCard]
    model_config = ConfigDict(from_attributes=True)


class SearchAllResponse(BaseModel):
    query: str
    page: int
    total_pages: int
    total_results: int
    results: list[MovieCard | TvCard]
    model_config = ConfigDict(from_attributes=True)


class TrendingMovieResponse(BaseModel):
    page: int
    total_pages: int
    total_results: int
    results: list[MovieCard]
    model_config = ConfigDict(from_attributes=True)


class TrendingTvResponse(BaseModel):
    page: int
    total_pages: int
    total_results: int
    results: list[TvCard]
    model_config = ConfigDict(from_attributes=True)


class MediaRecommendationsResponse(BaseModel):
    page: int
    total_pages:int
    total_results: int
    results: list[MovieCard | TvCard]
    model_config = ConfigDict(from_attributes=True)
