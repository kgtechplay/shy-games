from pydantic import BaseModel, Field


class PuzzlesConfigResponse(BaseModel):
    difficulty_min: int
    difficulty_max: int
    default_difficulty: int
    puzzle_types: list[str]


class PuzzleSessionCreateRequest(BaseModel):
    difficulty: int = Field(ge=1, le=10, default=5)


class PuzzleSessionNextRequest(BaseModel):
    difficulty: int | None = Field(default=None, ge=1, le=10)


class PuzzleOption(BaseModel):
    id: str
    text: str


class PuzzleView(BaseModel):
    session_id: str
    difficulty: int
    puzzle_type: str
    prompt: str
    options: list[PuzzleOption]
    diagram_text: str | None = None
    prompt_source: str


class PuzzleAnswerRequest(BaseModel):
    option_id: str = Field(min_length=1, max_length=10)


class PuzzleAnswerResponse(BaseModel):
    correct: bool
    explanation: str
    expected_answer: str | None = None
