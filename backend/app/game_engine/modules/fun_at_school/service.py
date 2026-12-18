from __future__ import annotations

import base64
import re
import secrets
from pathlib import Path
from typing import Literal

from fastapi import HTTPException, status
from openai import APIConnectionError, APIError, APITimeoutError
from pydantic import BaseModel, Field, ValidationError

from app.core.config import get_settings
from app.db.repositories import school_packs as school_pack_repo
from app.game_engine.modules.fun_at_school.types import (
    PlayerAnswer,
    QuestionType,
    StoredPack,
    StoredQuestion,
    StoredSession,
)
from app.schemas.auth import SessionUser
from app.schemas.email import EmailContentKind
from app.schemas.fun_at_school import (
    FunAtSchoolAnswerResponse,
    FunAtSchoolConfigResponse,
    FunAtSchoolLearnResponse,
    FunAtSchoolLearningImage,
    FunAtSchoolLearningSection,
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
from app.services.llm.client import completion_parameters, get_openai_client

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"
SKILLS_DIR = Path(__file__).resolve().parent / "skills"

ALLOWED_DIFFICULTIES = ["easy", "medium", "hard"]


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


class LLMLearningSection(BaseModel):
    heading: str = Field(min_length=1, max_length=120)
    body: str = Field(min_length=1, max_length=1200)


class LLMLearningContent(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    introduction: str = Field(min_length=1, max_length=800)
    sections: list[LLMLearningSection] = Field(min_length=2, max_length=6)
    key_points: list[str] = Field(min_length=3, max_length=8)


class LLMPackPayload(BaseModel):
    topic: str = Field(min_length=1, max_length=120)
    subject: str = Field(min_length=1, max_length=80)
    questions: list[LLMQuestion] = Field(default_factory=list)
    refusal: str | None = None
    safe_alternatives: list[str] = Field(default_factory=list)


class LLMPackWithLearningPayload(LLMPackPayload):
    learning_content: LLMLearningContent


MAX_LEARNING_IMAGES = 4
MAX_LEARNING_IMAGE_BYTES = 1_500_000


_PACKS: dict[str, StoredPack] = {}
_SESSIONS: dict[str, StoredSession] = {}


def _uses_supabase() -> bool:
    return get_settings().uses_supabase


def _save_pack(pack: StoredPack) -> StoredPack:
    if _uses_supabase():
        return school_pack_repo.save_pack(pack)
    _PACKS[pack.pack_id] = pack
    return pack


def _get_pack(pack_id: str) -> StoredPack | None:
    if _uses_supabase():
        return school_pack_repo.get_pack(pack_id)
    return _PACKS.get(pack_id)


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
    generate_learning_content: bool = False,
) -> str:
    prompt_template = _read_markdown(PROMPTS_DIR / "generate_pack.md")
    structured_output = _read_markdown(PROMPTS_DIR / "structured_output.md")
    guardrails = _read_markdown(SKILLS_DIR / "child_safety_guardrails.md")
    instructions = admin_prompt.strip() or "No extra admin instructions. Follow the default school-friendly style."
    prompt = (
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
    if generate_learning_content:
        prompt += "\n\n" + _read_markdown(PROMPTS_DIR / "generate_learning.md")
    return prompt


def _generate_with_openai(
    *,
    topic: str,
    subject: str,
    difficulty: str,
    question_count: int,
    multiple_choice_count: int,
    text_count: int,
    admin_prompt: str,
    source_material: str = "",
    generate_learning_content: bool = False,
) -> tuple[list[StoredQuestion], dict]:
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
        generate_learning_content=generate_learning_content,
    )
    user_message = (
        f"Generate {question_count} Fun@School questions now "
        f"({multiple_choice_count} multiple choice, {text_count} text)."
    )
    if generate_learning_content:
        user_message += " Also write the learning content that explains this topic."
    if source_material:
        user_message += (
            "\n\nBase every question on the following source material.\n"
            f"<source_material>\n{source_material}\n</source_material>"
        )
    response_format = LLMPackWithLearningPayload if generate_learning_content else LLMPackPayload
    completion = client.beta.chat.completions.parse(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": user_message},
        ],
        response_format=response_format,
        **completion_parameters(),
    )
    message = completion.choices[0].message
    parsed = message.parsed
    if parsed is None:
        raise ValueError("The model did not return a structured Fun@School payload.")
    questions = _validate_llm_questions(
        parsed,
        multiple_choice_count=multiple_choice_count,
        text_count=text_count,
    )
    learning_content: dict = {}
    if generate_learning_content:
        learning = getattr(parsed, "learning_content", None)
        if learning is None:
            raise ValueError("The model did not return learning content.")
        learning_content = learning.model_dump()
    return questions, learning_content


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
        status="active" if pack.published else "archived",
        created_by=pack.created_by,
        prompt_source=pack.prompt_source,
        source_label=pack.source_label,
        has_learning_content=bool(pack.learning_content),
    )


def _to_pack_detail(pack: StoredPack) -> FunAtSchoolPackDetail:
    summary = _to_pack_summary(pack)
    return FunAtSchoolPackDetail(
        **summary.model_dump(),
        admin_prompt=pack.admin_prompt,
        questions_preview=[_to_public_question(question) for question in pack.questions],
        learning_title=str((pack.learning_content or {}).get("title") or ""),
    )


def list_packs(*, include_archived: bool = False) -> list[FunAtSchoolPackSummary]:
    """Active packs only by default; admins pass include_archived=True."""
    if _uses_supabase():
        packs = school_pack_repo.list_packs(include_archived=include_archived)
    else:
        packs = list(_PACKS.values())
        if not include_archived:
            packs = [pack for pack in packs if pack.published]
    return [_to_pack_summary(pack) for pack in sorted(packs, key=lambda item: item.topic.lower())]


def get_fun_at_school_config() -> FunAtSchoolConfigResponse:
    return FunAtSchoolConfigResponse(
        # Players only see Active packs, and never the admin's source file name.
        packs=[pack.model_copy(update={"source_label": ""}) for pack in list_packs()],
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
    source_material: str = "",
    source_label: str = "",
    generate_learning_content: bool = True,
    learning_images: list[dict] | None = None,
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
    learning_content: dict = {}
    try:
        questions, learning_content = _generate_with_openai(
            topic=topic.strip(),
            subject=subject.strip(),
            difficulty=cleaned_difficulty,
            question_count=question_count,
            multiple_choice_count=multiple_choice_count,
            text_count=text_count,
            admin_prompt=admin_prompt,
            source_material=source_material,
            generate_learning_content=generate_learning_content,
        )
    except HTTPException:
        raise
    except (APIConnectionError, APITimeoutError, APIError, ValidationError, ValueError) as exc:
        # The fallback bank has no topic write-up and knows nothing about source material.
        if source_material or generate_learning_content:
            reason = str(exc) if isinstance(exc, ValueError) else exc.__class__.__name__
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=(
                    "The AI could not create this pack right now ("
                    f"{reason}). Nothing was saved - please try again, or shorten or adjust the material."
                ),
            ) from exc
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
        published=True,  # new packs start Active; archive them from the admin console
        prompt_source=prompt_source,
        questions=questions,
        source_text=source_material,
        source_label=source_label,
        learning_content=learning_content,
        learning_images=learning_images or [],
    )
    pack = _save_pack(pack)
    return _to_pack_detail(pack)


def _image_content_type(data: bytes) -> str | None:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if len(data) >= 12 and data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def read_learning_images(uploads: list[tuple[str, bytes]]) -> list[dict]:
    """Validate admin image uploads and store them as data URLs on the pack."""
    if len(uploads) > MAX_LEARNING_IMAGES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Attach at most {MAX_LEARNING_IMAGES} learning images.",
        )

    images: list[dict] = []
    for index, (filename, data) in enumerate(uploads, start=1):
        if not data:
            continue
        if len(data) > MAX_LEARNING_IMAGE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"{filename or 'Image'} is larger than 1.5 MB.",
            )
        content_type = _image_content_type(data)
        if content_type is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Learning images must be PNG, JPEG, or WebP.",
            )
        safe_name = (filename or f"image-{index}").rsplit("/", 1)[-1].rsplit("\\", 1)[-1][:120]
        encoded = base64.b64encode(data).decode("ascii")
        images.append(
            {
                "id": f"img{index}",
                "filename": safe_name,
                "content_type": content_type,
                "caption": safe_name,
                "data_url": f"data:{content_type};base64,{encoded}",
            }
        )
    return images


def get_learning_content(pack_id: str) -> FunAtSchoolLearnResponse:
    pack = _get_pack(pack_id)
    if pack is None or not pack.published:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fun@School pack not found.")
    content = pack.learning_content or {}
    if not content:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="This pack does not have learning content.",
        )
    return FunAtSchoolLearnResponse(
        pack_id=pack.pack_id,
        topic=pack.topic,
        subject=pack.subject,
        title=str(content.get("title") or pack.topic),
        introduction=str(content.get("introduction") or ""),
        sections=[
            FunAtSchoolLearningSection(heading=str(item.get("heading") or ""), body=str(item.get("body") or ""))
            for item in content.get("sections") or []
            if isinstance(item, dict)
        ],
        key_points=[str(item) for item in content.get("key_points") or [] if str(item).strip()],
        images=[
            FunAtSchoolLearningImage(
                id=str(item.get("id") or f"img{index}"),
                filename=str(item.get("filename") or ""),
                content_type=str(item.get("content_type") or "image/png"),
                data_url=str(item.get("data_url") or ""),
                caption=str(item.get("caption") or item.get("filename") or ""),
            )
            for index, item in enumerate(pack.learning_images or [], start=1)
            if isinstance(item, dict) and item.get("data_url")
        ],
    )


def set_pack_status(pack_id: str, new_status: str) -> FunAtSchoolPackSummary:
    """Archive a pack (hidden from players) or make it Active again."""
    active = new_status == "active"
    if _uses_supabase():
        updated = school_pack_repo.set_pack_active(pack_id, active)
    else:
        updated = _PACKS.get(pack_id)
        if updated is not None:
            updated.published = active
    if updated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fun@School pack not found.")
    return _to_pack_summary(updated)


def create_session(pack_id: str, player: SessionUser) -> FunAtSchoolSessionView:
    pack = _get_pack(pack_id)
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

    pack = _get_pack(session.pack_id)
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
        f"Name: {result.topic}",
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

    pack = _get_pack(session.pack_id)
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
