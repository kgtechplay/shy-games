from pydantic import BaseModel, Field


class QuizzoTopic(BaseModel):
    id: str
    title: str
    summary: str


class QuizzoConfigResponse(BaseModel):
    suggested_topics: list[QuizzoTopic]
    difficulty_levels: list[str]
    default_difficulty: str
    modes: list[str]


class QuizzoSessionCreateRequest(BaseModel):
    topic: str = Field(min_length=1, max_length=80)
    difficulty: str = Field(default="medium")
    mode: str = Field(default="Text")


class QuizzoQuestionOption(BaseModel):
    id: str
    text: str


class QuizzoQuestionView(BaseModel):
    index: int
    total: int
    prompt: str
    options: list[QuizzoQuestionOption]


class QuizzoSessionView(BaseModel):
    session_id: str
    topic: str
    difficulty: str
    mode: str
    score: int
    completed: bool
    current_question: QuizzoQuestionView | None
    prompt_source: str


class QuizzoAnswerRequest(BaseModel):
    option_id: str = Field(min_length=1)


class QuizzoAnswerResponse(BaseModel):
    correct: bool
    correct_option_id: str
    explanation: str
    score: int
    completed: bool
    current_question: QuizzoQuestionView | None
