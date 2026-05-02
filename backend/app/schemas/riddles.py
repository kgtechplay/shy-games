from pydantic import BaseModel, Field


class RiddlesConfigResponse(BaseModel):
    difficulty_min: int
    difficulty_max: int
    default_difficulty: int


class RiddleSessionCreateRequest(BaseModel):
    difficulty: int = Field(ge=1, le=5)


class RiddleOption(BaseModel):
    id: str
    text: str


class RiddleView(BaseModel):
    session_id: str
    difficulty: int
    prompt: str
    options: list[RiddleOption]
    prompt_source: str


class RiddleAnswerRequest(BaseModel):
    option_id: str = Field(min_length=1)


class RiddleAnswerResponse(BaseModel):
    correct: bool
    explanation: str
    expected_answer: str


class RiddleNextRequest(BaseModel):
    difficulty: int | None = Field(default=None, ge=1, le=5)
