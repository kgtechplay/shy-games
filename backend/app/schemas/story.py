from pydantic import BaseModel, Field


class StoryConfigResponse(BaseModel):
    moods: list[str]
    objects: list[str]
    lengths: list[str]
    default_length: str


class StoryCreateRequest(BaseModel):
    topic: str = Field(min_length=1, max_length=100)
    moods: list[str] = Field(min_length=1, max_length=4)
    objects: list[str] = Field(min_length=1, max_length=8)
    length: str = Field(min_length=1, max_length=20)


class StoryQuizOption(BaseModel):
    id: str
    text: str


class StoryQuizQuestionView(BaseModel):
    index: int
    total: int
    prompt: str
    options: list[StoryQuizOption]


class StorySessionView(BaseModel):
    session_id: str
    title: str
    topic: str
    moods: list[str]
    objects: list[str]
    length: str
    story_text: str
    score: int
    quiz_started: bool
    completed: bool
    current_question: StoryQuizQuestionView | None
    prompt_source: str


class StoryStartQuizResponse(BaseModel):
    current_question: StoryQuizQuestionView


class StoryAnswerRequest(BaseModel):
    option_id: str = Field(min_length=1)


class StoryAnswerResponse(BaseModel):
    correct: bool
    explanation: str
    score: int
    completed: bool
    current_question: StoryQuizQuestionView | None
