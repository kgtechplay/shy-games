from typing import Literal

from pydantic import BaseModel, Field


QuestionType = Literal["multiple_choice", "text"]
PackStatus = Literal["active", "archived"]


class FunAtSchoolOption(BaseModel):
    id: str
    text: str


class FunAtSchoolQuestionPublic(BaseModel):
    id: str
    subject: str
    question_type: QuestionType
    prompt: str
    options: list[FunAtSchoolOption] = Field(default_factory=list)


class FunAtSchoolQuestionReview(BaseModel):
    id: str
    subject: str
    question_type: QuestionType
    prompt: str
    options: list[FunAtSchoolOption] = Field(default_factory=list)
    player_answer: str
    correct_answer: str
    is_correct: bool
    explanation: str


class FunAtSchoolPackSummary(BaseModel):
    pack_id: str
    topic: str
    subject: str
    difficulty: str
    question_count: int
    multiple_choice_count: int
    text_count: int
    status: PackStatus = "active"
    created_by: str
    prompt_source: str
    source_label: str = ""
    has_learning_content: bool = False


class FunAtSchoolLearningSection(BaseModel):
    heading: str
    body: str


class FunAtSchoolLearningImage(BaseModel):
    id: str
    filename: str
    content_type: str
    data_url: str
    caption: str = ""


class FunAtSchoolLearnResponse(BaseModel):
    pack_id: str
    topic: str
    subject: str
    title: str
    introduction: str
    sections: list[FunAtSchoolLearningSection] = Field(default_factory=list)
    key_points: list[str] = Field(default_factory=list)
    images: list[FunAtSchoolLearningImage] = Field(default_factory=list)


class FunAtSchoolPackDetail(FunAtSchoolPackSummary):
    admin_prompt: str
    questions_preview: list[FunAtSchoolQuestionPublic]
    learning_title: str = ""


class FunAtSchoolConfigResponse(BaseModel):
    packs: list[FunAtSchoolPackSummary]
    difficulty_levels: list[str]
    admin_response_email_configured: bool


class FunAtSchoolSessionCreateRequest(BaseModel):
    pack_id: str = Field(min_length=1)


class FunAtSchoolSessionView(BaseModel):
    session_id: str
    pack_id: str
    topic: str
    subject: str
    difficulty: str
    score: int
    total_questions: int
    answered_count: int
    completed: bool
    current_question: FunAtSchoolQuestionPublic | None = None


class FunAtSchoolAnswerRequest(BaseModel):
    answer: str = Field(min_length=1, max_length=400)


class FunAtSchoolAnswerResponse(BaseModel):
    accepted: bool = True
    score: int
    answered_count: int
    total_questions: int
    completed: bool
    current_question: FunAtSchoolQuestionPublic | None = None


class FunAtSchoolRoundResult(BaseModel):
    session_id: str
    topic: str
    subject: str
    difficulty: str
    player_login_id: str
    player_display_name: str
    score: int
    total_questions: int
    reviews: list[FunAtSchoolQuestionReview]
    email_status: str
    admin_response_email: str | None = None
