from pydantic import BaseModel, Field


class PlacesConfigResponse(BaseModel):
    difficulty_min: int
    difficulty_max: int
    default_difficulty: int
    question_types: list[str]


class PlacesSessionCreateRequest(BaseModel):
    difficulty: int = Field(ge=1, le=5)


class PlaceOption(BaseModel):
    id: str
    text: str


class PlaceQuestionView(BaseModel):
    session_id: str
    difficulty: int
    question_type: str
    prompt: str
    options: list[PlaceOption]
    visual_type: str | None
    visual_value: str | None
    visual_caption: str | None
    prompt_source: str


class PlaceAnswerRequest(BaseModel):
    option_id: str = Field(min_length=1)


class PlaceAnswerResponse(BaseModel):
    correct: bool
    explanation: str
    expected_answer: str


class PlaceNextRequest(BaseModel):
    difficulty: int | None = Field(default=None, ge=1, le=5)
