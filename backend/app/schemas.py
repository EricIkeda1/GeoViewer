from pydantic import BaseModel, Field


class PredictionRequest(BaseModel):
    """Feature values for one geographic cell."""

    features: dict[str, str | int | float | bool | None] = Field(
        ..., description="Features used during model training."
    )


class PredictionResponse(BaseModel):
    model: str
    probability: float = Field(ge=0, le=1)
    interpretation: str
    disclaimer: str
