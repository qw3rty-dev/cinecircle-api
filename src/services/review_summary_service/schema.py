from pydantic import BaseModel, ConfigDict


class GroqReviewResponse(BaseModel):
    overview: str
    positives: list[str]
    negatives: list[str]
    model_config = ConfigDict(extra="forbid")

