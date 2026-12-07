from __future__ import annotations

import re
import secrets
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from fastapi import HTTPException, status
from openai import APIConnectionError, APIError, APITimeoutError
from pydantic import BaseModel, Field, ValidationError

from app.core.config import get_settings
from app.schemas.auth import SessionUser
from app.schemas.email import EmailContentKind
from app.schemas.fun_at_school import (
    FunAtSchoolAnswerResponse,
    FunAtSchoolConfigResponse,
    FunAtSchoolOption,
    FunAtSchoolPackDetail,
    FunAtSchoolPackSummary,
    FunAtSchoolQuestionPublic,
    FunAtSchoolQuestionReview,
    FunAtSchoolRoundResult,
    FunAtSchoolSessionView,
)
from app.services.auth import service as auth_service
from app.services.email.client import EmailConfigurationError, EmailDeliveryError
from app.services.email.service import send_message
from app.services.llm.client import get_openai_client

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"
SKILLS_DIR = Path(__file__).resolve().parent / "skills"

ALLOWED_DIFFICULTIES = ["easy", "medium", "hard"]
QuestionType = Literal["multiple_choice", "text"]


@dataclass
class StoredQuestion:
    id: str
    subject: str
    question_type: QuestionType
    prompt: str
    options: list[tuple[str, str]]
    correct_option_id: str | None
    correct_answer_text: str
    accepted_answers: list[str]
    explanation: str


@dataclass
class StoredPack:
    pack_id: str
    topic: str
    subject: str
    difficulty: str
    admin_prompt: str
    created_by: str
    published: bool
    prompt_source: str
    questions: list[StoredQuestion]


@dataclass
class PlayerAnswer:
    question_id: str
    raw_answer: str
    is_correct: bool


@dataclass
class StoredSession:
    session_id: str
    pack_id: str
    player_login_id: str
    player_display_name: str
    position: int = 0
    score: int = 0
    answers: list[PlayerAnswer] = field(default_factory=list)
    completed: bool = False
    result_emailed: bool = False


class LLMOption(BaseModel):
    id: Literal["a", "b", "c", "d"]
    text: str = Field(min_length=1, max_length=220)


class LLMQuestion(BaseModel):
    subject: str = Field(min_length=1, max_length=80)
    question_type: QuestionType
    prompt: str = Field(min_length=1, max_length=400)
    options: list[LLMOption] = Field(default_factory=list)
    correct_option_id: Literal["a", "b", "c", "d"] | None = None
    correct_answer_text: str = Field(min_length=1, max_length=220)
    accepted_answers: list[str] = Field(default_factory=list)
    explanation: str = Field(min_length=1, max_length=500)


class LLMPackPayload(BaseModel):
    topic: str = Field(min_length=1, max_length=120)
    subject: str = Field(min_length=1, max_length=80)
    questions: list[LLMQuestion] = Field(default_factory=list)
    refusal: str | None = None
    safe_alternatives: list[str] = Field(default_factory=list)


_PACKS: dict[str, StoredPack] = {}
_SESSIONS: dict[str, StoredSession] = {}


def _read_markdown(path: Path) -> str:
    return path.read_text(encoding="utf-8").strip()


def _normalize_answer(value: str) -> str:
    cleaned = value.strip().lower()
    cleaned = re.sub(r"[^\w\s]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip()


def _fallback_pack(topic: str, subject: str, difficulty: str) -> list[StoredQuestion]:
    return [
        StoredQuestion(
            id="q1",
            subject=subject,
            question_type="multiple_choice",
            prompt=f"In the topic '{topic}', which unit is commonly used to measure force?",
            options=[("a", "Newton"), ("b", "Liter"), ("c", "Celsius"), ("d", "Pixel")],
            correct_option_id="a",
            correct_answer_text="Newton",
            accepted_answers=["newton", "n"],
            explanation="Force is measured in newtons in everyday science classes.",
        ),
        StoredQuestion(
            id="q2",
            subject=subject,
            question_type="multiple_choice",
            prompt="Which planet is known as the Red Planet?",
            options=[("a", "Venus"), ("b", "Mars"), ("c", "Jupiter"), ("d", "Mercury")],
            correct_option_id="b",
            correct_answer_text="Mars",
            accepted_answers=["mars"],
            explanation="Mars looks reddish because of iron-rich dust on its surface.",
        ),
        StoredQuestion(
            id="q3",
            subject=subject,
            question_type="multiple_choice",
            prompt="What is 12 x 8?",
            options=[("a", "86"), ("b", "96"), ("c", "108"), ("d", "88")],
            correct_option_id="b",
            correct_answer_text="96",
            accepted_answers=["96"],
            explanation="12 times 8 equals 96.",
        ),
        StoredQuestion(
            id="q4",
            subject=subject,
            question_type="multiple_choice",
            prompt="Which ocean is the largest on Earth?",
            options=[("a", "Atlantic"), ("b", "Indian"), ("c", "Arctic"), ("d", "Pacific")],
            correct_option_id="d",
            correct_answer_text="Pacific",
            accepted_answers=["pacific", "pacific ocean"],
            explanation="The Pacific Ocean is the largest and deepest ocean basin.",
        ),
        StoredQuestion(
            id="q5",
            subject=subject,
            question_type="text",
            prompt="What gas do plants mainly absorb for photosynthesis?",
            options=[],
            correct_option_id=None,
            correct_answer_text="Carbon dioxide",
            accepted_answers=["carbon dioxide", "co2", "co₂"],
            explanation="Plants take in carbon dioxide and release oxygen during photosynthesis.",
        ),
        StoredQuestion(
            id="q6",
            subject=subject,
            question_type="text",
            prompt=f"Name one keyword that fits the school topic '{topic}'.",
            options=[],
            correct_option_id=None,
            correct_answer_text=topic.split()[0] if topic.strip() else "learning",
            accepted_answers=[topic.split()[0].lower()] if topic.strip() else ["learning"],
            explanation="Any clear topic keyword shows you understood the theme of this round.",
        ),
    ]


def _validate_llm_questions(
    payload: LLMPackPayload,
    *,
    multiple_choice_count: int,
    text_count: int,
) -> list[StoredQuestion]:
    if payload.refusal:
        suggestions = ", ".join(payload.safe_alternatives[:3])
        detail = payload.refusal
        if suggestions:
            detail = f"{detail} Try: {suggestions}."
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)

    if not payload.questions:
        raise ValueError("The model returned no questions.")

    questions: list[StoredQuestion] = []
    for index, item in enumerate(payload.questions, start=1):
        if item.question_type == "multiple_choice":
            if len(item.options) != 4:
                raise ValueError("Multiple-choice questions must include exactly 4 options.")
            if item.correct_option_id is None:
                raise ValueError("Multiple-choice questions need a correct_option_id.")
            option_ids = {option.id for option in item.options}
            if option_ids != {"a", "b", "c", "d"}:
                raise ValueError("Multiple-choice option ids must be a, b, c, and d.")
            correct_text = next(
                (option.text for option in item.options if option.id == item.correct_option_id),
                item.correct_answer_text,
            )
            questions.append(
                StoredQuestion(
                    id=f"q{index}",
                    subject=item.subject.strip() or payload.subject,
                    question_type="multiple_choice",
                    prompt=item.prompt.strip(),
                    options=[(option.id, option.text.strip()) for option in item.options],
                    correct_option_id=item.correct_option_id,
                    correct_answer_text=correct_text.strip(),
                    accepted_answers=[],
                    explanation=item.explanation.strip(),
                )
            )
        else:
            accepted = [value.strip() for value in item.accepted_answers if value.strip()]
            preferred = item.correct_answer_text.strip()
            if preferred and preferred not in accepted:
                accepted.insert(0, preferred)
            if not accepted:
                raise ValueError("Text questions need at least one accepted answer.")
            questions.append(
                StoredQuestion(
                    id=f"q{index}",
                    subject=item.subject.strip() or payload.subject,
                    question_type="text",
                    prompt=item.prompt.strip(),
                    options=[],
                    correct_option_id=None,
                    correct_answer_text=preferred,
                    accepted_answers=accepted,
                    explanation=item.explanation.strip(),
                )
            )

    mc_count = sum(1 for question in questions if question.question_type == "multiple_choice")
    text_actual = sum(1 for question in questions if question.question_type == "text")
    if mc_count < max(1, multiple_choice_count // 2) and multiple_choice_count > 0:
        raise ValueError("Not enough multiple-choice questions were generated.")
    if text_actual < max(0, text_count // 2) and text_count > 0:
        raise ValueError("Not enough text questions were generated.")

    return questions


def _build_generation_prompt(
    *,
    topic: str,
    subject: str,
    difficulty: str,
    question_count: int,
    multiple_choice_count: int,
    text_count: int,
    admin_prompt: str,
) -> str:
    prompt_template = _read_markdown(PROMPTS_DIR / "generate_pack.md")
    structured_output = _read_markdown(PROMPTS_DIR / "structured_output.md")
    guardrails = _read_markdown(SKILLS_DIR / "child_safety_guardrails.md")
    instructions = admin_prompt.strip() or "No extra admin instructions. Follow the default school-friendly style."
    return (
        prompt_template.replace("{{topic}}", topic)
        .replace("{{subject}}", subject)
        .replace("{{difficulty}}", difficulty)
        .replace("{{question_count}}", str(question_count))
        .replace("{{multiple_choice_count}}", str(multiple_choice_count))
        .replace("{{text_count}}", str(text_count))
        .replace("{{admin_prompt}}", instructions)
        + "\n\n"
        + structured_output
        + "\n\n"
        + guardrails
    )


def _generate_with_openai(
    *,
    topic: str,
    subject: str,
    difficulty: str,
    question_count: int,
    multiple_choice_count: int,
    text_count: int,
    admin_prompt: str,
) -> list[StoredQuestion]:
    settings = get_settings()
    if not settings.openai_api_key:
        raise ValueError("OpenAI API key is missing.")

    client = get_openai_client()
    prompt = _build_generation_prompt(
        topic=topic,
        subject=subject,
        difficulty=difficulty,
        question_count=question_count,
        multiple_choice_count=multiple_choice_count,
        text_count=text_count,
        admin_prompt=admin_prompt,
    )
    completion = client.beta.chat.completions.parse(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": prompt},
            {
                "role": "user",
                "content": (
                    f"Generate {question_count} Fun@School questions now "
                    f"({multiple_choice_count} multiple choice, {text_count} text)."
                ),
            },
        ],
        response_format=LLMPackPayload,
        temperature=0.7,
    )
    message = completion.choices[0].message
    parsed = message.parsed
    if parsed is None:
        raise ValueError("The model did not return a structured Fun@School payload.")
    return _validate_llm_questions(
        parsed,
        multiple_choice_count=multiple_choice_count,
        text_count=text_count,
    )


def _to_public_question(question: StoredQuestion) -> FunAtSchoolQuestionPublic:
    return FunAtSchoolQuestionPublic(
        id=question.id,
        subject=question.subject,
        question_type=question.question_type,
        prompt=question.prompt,
        options=[FunAtSchoolOption(id=option_id, text=text) for option_id, text in question.options],
    )


def _to_pack_summary(pack: StoredPack) -> FunAtSchoolPackSummary:
    return FunAtSchoolPackSummary(
        pack_id=pack.pack_id,
        topic=pack.topic,
        subject=pack.subject,
        difficulty=pack.difficulty,
        question_count=len(pack.questions),
        multiple_choice_count=sum(1 for item in pack.questions if item.question_type == "multiple_choice"),
        text_count=sum(1 for item in pack.questions if item.question_type == "text"),
        published=pack.published,
        created_by=pack.created_by,
        prompt_source=pack.prompt_source,
    )


def _to_pack_detail(pack: StoredPack) -> FunAtSchoolPackDetail:
    summary = _to_pack_summary(pack)
    return FunAtSchoolPackDetail(
        **summary.model_dump(),
        admin_prompt=pack.admin_prompt,
        questions_preview=[_to_public_question(question) for question in pack.questions],
    )


def list_packs(*, include_unpublished: bool = False) -> list[FunAtSchoolPackSummary]:
    packs = list(_PACKS.values())
    if not include_unpublished:
        packs = [pack for pack in packs if pack.published]
    return [_to_pack_summary(pack) for pack in sorted(packs, key=lambda item: item.topic.lower())]


def get_fun_at_school_config() -> FunAtSchoolConfigResponse:
    return FunAtSchoolConfigResponse(
        packs=list_packs(include_unpublished=False),
        difficulty_levels=ALLOWED_DIFFICULTIES,
        admin_response_email_configured=bool(auth_service.get_admin_response_email()),
    )


def generate_pack_from_admin(
    *,
    created_by: str,
    topic: str,
    subject: str,
    difficulty: str,
    question_count: int,
    multiple_choice_count: int,
    text_count: int,
    admin_prompt: str,
    publish: bool,
) -> FunAtSchoolPackDetail:
    cleaned_difficulty = difficulty.lower().strip()
    if cleaned_difficulty not in ALLOWED_DIFFICULTIES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported difficulty.")
    if multiple_choice_count + text_count != question_count:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="multiple_choice_count + text_count must equal question_count.",
        )
    if question_count < 1:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="question_count must be at least 1.")

    prompt_source = "openai"
    try:
        questions = _generate_with_openai(
            topic=topic.strip(),
            subject=subject.strip(),
            difficulty=cleaned_difficulty,
            question_count=question_count,
            multiple_choice_count=multiple_choice_count,
            text_count=text_count,
            admin_prompt=admin_prompt,
        )
    except HTTPException:
        raise
    except (APIConnectionError, APITimeoutError, APIError, ValidationError, ValueError) as exc:
        questions = _fallback_pack(topic.strip(), subject.strip(), cleaned_difficulty)[:question_count]
        prompt_source = f"fallback_local_bank:{exc.__class__.__name__}"

    pack_id = secrets.token_urlsafe(10)
    pack = StoredPack(
        pack_id=pack_id,
        topic=topic.strip(),
        subject=subject.strip(),
        difficulty=cleaned_difficulty,
        admin_prompt=admin_prompt.strip(),
        created_by=created_by,
        published=publish,
        prompt_source=prompt_source,
        questions=questions,
    )
    _PACKS[pack_id] = pack
    return _to_pack_detail(pack)


def create_session(pack_id: str, player: SessionUser) -> FunAtSchoolSessionView:
    pack = _PACKS.get(pack_id)
    if pack is None or not pack.published:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fun@School pack not found.")

    session_id = secrets.token_urlsafe(12)
    session = StoredSession(
        session_id=session_id,
        pack_id=pack.pack_id,
        player_login_id=player.login_id,
        player_display_name=player.display_name,
    )
    _SESSIONS[session_id] = session
    return _session_view(session, pack)


def _session_view(session: StoredSession, pack: StoredPack) -> FunAtSchoolSessionView:
    current = None
    if not session.completed and session.position < len(pack.questions):
        current = _to_public_question(pack.questions[session.position])
    return FunAtSchoolSessionView(
        session_id=session.session_id,
        pack_id=pack.pack_id,
        topic=pack.topic,
        subject=pack.subject,
        difficulty=pack.difficulty,
        score=session.score,
        total_questions=len(pack.questions),
        answered_count=len(session.answers),
        completed=session.completed,
        current_question=current,
    )


def _is_answer_correct(question: StoredQuestion, raw_answer: str) -> bool:
    if question.question_type == "multiple_choice":
        return raw_answer.strip().lower() == (question.correct_option_id or "").lower()

    normalized = _normalize_answer(raw_answer)
    accepted = {_normalize_answer(value) for value in question.accepted_answers}
    accepted.add(_normalize_answer(question.correct_answer_text))
    return normalized in accepted


def submit_answer(session_id: str, answer: str) -> FunAtSchoolAnswerResponse:
    session = _SESSIONS.get(session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fun@School session not found.")
    if session.completed:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This round is already complete.")

    pack = _PACKS.get(session.pack_id)
    if pack is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fun@School pack not found.")

    question = pack.questions[session.position]
    is_correct = _is_answer_correct(question, answer)
    if is_correct:
        session.score += 1

    session.answers.append(
        PlayerAnswer(
            question_id=question.id,
            raw_answer=answer.strip(),
            is_correct=is_correct,
        )
    )
    session.position += 1
    session.completed = session.position >= len(pack.questions)

    return FunAtSchoolAnswerResponse(
        score=session.score,
        answered_count=len(session.answers),
        total_questions=len(pack.questions),
        completed=session.completed,
        current_question=None
        if session.completed
        else _to_public_question(pack.questions[session.position]),
    )


def _format_player_answer(question: StoredQuestion, raw_answer: str) -> str:
    if question.question_type == "multiple_choice":
        match = next((text for option_id, text in question.options if option_id == raw_answer.lower()), None)
        return match or raw_answer
    return raw_answer


def _build_reviews(session: StoredSession, pack: StoredPack) -> list[FunAtSchoolQuestionReview]:
    answer_map = {item.question_id: item for item in session.answers}
    reviews: list[FunAtSchoolQuestionReview] = []
    for question in pack.questions:
        player_answer = answer_map.get(question.id)
        raw = player_answer.raw_answer if player_answer else ""
        reviews.append(
            FunAtSchoolQuestionReview(
                id=question.id,
                subject=question.subject,
                question_type=question.question_type,
                prompt=question.prompt,
                options=[FunAtSchoolOption(id=option_id, text=text) for option_id, text in question.options],
                player_answer=_format_player_answer(question, raw),
                correct_answer=question.correct_answer_text,
                is_correct=bool(player_answer and player_answer.is_correct),
                explanation=question.explanation,
            )
        )
    return reviews


def _email_round_result(result: FunAtSchoolRoundResult) -> str:
    admin_email = auth_service.get_admin_response_email()
    if not admin_email:
        return "skipped_no_admin_response_email"

    lines = [
        f"Fun@School round complete",
        f"Player: {result.player_display_name} ({result.player_login_id})",
        f"Topic: {result.topic}",
        f"Subject: {result.subject}",
        f"Difficulty: {result.difficulty}",
        f"Score: {result.score}/{result.total_questions}",
        "",
        "Question review:",
    ]
    for index, review in enumerate(result.reviews, start=1):
        lines.extend(
            [
                f"{index}. [{review.subject}] {review.prompt}",
                f"   Player answer: {review.player_answer}",
                f"   Correct answer: {review.correct_answer}",
                f"   Result: {'Correct' if review.is_correct else 'Incorrect'}",
                f"   Explanation: {review.explanation}",
                "",
            ]
        )

    try:
        send_message(
            to=[admin_email],
            subject=f"Fun@School result: {result.player_display_name} scored {result.score}/{result.total_questions}",
            text_body="\n".join(lines),
            content_kind=EmailContentKind.GAME_SUMMARY,
        )
        return "sent"
    except EmailConfigurationError as exc:
        return f"skipped:{exc}"
    except EmailDeliveryError as exc:
        return f"failed:{exc}"


def finish_round(session_id: str) -> FunAtSchoolRoundResult:
    session = _SESSIONS.get(session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fun@School session not found.")
    if not session.completed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Finish the round after every question has been answered.",
        )

    pack = _PACKS.get(session.pack_id)
    if pack is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fun@School pack not found.")

    reviews = _build_reviews(session, pack)
    result = FunAtSchoolRoundResult(
        session_id=session.session_id,
        topic=pack.topic,
        subject=pack.subject,
        difficulty=pack.difficulty,
        player_login_id=session.player_login_id,
        player_display_name=session.player_display_name,
        score=session.score,
        total_questions=len(pack.questions),
        reviews=reviews,
        email_status="already_sent" if session.result_emailed else "pending",
        admin_response_email=auth_service.get_admin_response_email(),
    )

    if not session.result_emailed:
        result.email_status = _email_round_result(result)
        session.result_emailed = result.email_status == "sent"

    return result
