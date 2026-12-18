from __future__ import annotations

import re
import secrets
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from fastapi import HTTPException, status
from openai import APIConnectionError, APIError, APITimeoutError
from pydantic import BaseModel, Field, ValidationError

from app.core.config import get_settings
from app.schemas.quizzo import (
    QuizzoAnswerResponse,
    QuizzoConfigResponse,
    QuizzoQuestionOption,
    QuizzoQuestionView,
    QuizzoSessionCreateRequest,
    QuizzoSessionView,
    QuizzoTopic,
)
from app.services.llm.client import completion_parameters, get_openai_client

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"
SKILLS_DIR = Path(__file__).resolve().parent / "skills"

ALLOWED_DIFFICULTIES = ["easy", "medium", "hard"]
ALLOWED_MODES = ["Text", "Audio", "Mixed"]
DEFAULT_DIFFICULTY = "medium"

SUGGESTED_TOPICS = [
    QuizzoTopic(id="glow-creatures", title="Glow-in-the-Dark Creatures", summary="Animals and ocean life that make their own light."),
    QuizzoTopic(id="ancient-inventions", title="Ancient Inventions", summary="Smart ideas people created long before modern gadgets."),
    QuizzoTopic(id="weird-weather", title="Weird Weather", summary="Storms, skies, and unusual natural weather events."),
    QuizzoTopic(id="hidden-codes", title="Hidden Codes", summary="Ciphers, secret messages, and clever ways to share information."),
    QuizzoTopic(id="space-mysteries", title="Space Mysteries", summary="Planets, stars, black holes, and puzzling parts of space."),
]


@dataclass
class Question:
    prompt: str
    options: list[tuple[str, str]]
    correct_option_id: str
    explanation: str


@dataclass
class Session:
    session_id: str
    topic: str
    difficulty: str
    mode: str
    prompt_source: str
    score: int
    position: int
    questions: list[Question]


class LLMQuizOption(BaseModel):
    id: Literal["a", "b", "c", "d"]
    text: str = Field(min_length=1, max_length=200)


class LLMQuizQuestion(BaseModel):
    prompt: str = Field(min_length=1, max_length=300)
    options: list[LLMQuizOption]
    correct_option_id: Literal["a", "b", "c", "d"]
    explanation: str = Field(min_length=1, max_length=500)


class LLMQuizPayload(BaseModel):
    topic: str = Field(min_length=1, max_length=80)
    difficulty: str = Field(min_length=1, max_length=20)
    questions: list[LLMQuizQuestion] = Field(default_factory=list)
    refusal: str | None = None
    safe_alternatives: list[str] = Field(default_factory=list)


class LLMTopicSuggestion(BaseModel):
    title: str = Field(min_length=1, max_length=80)
    summary: str = Field(min_length=1, max_length=160)


class LLMTopicSuggestionsPayload(BaseModel):
    suggested_topics: list[LLMTopicSuggestion] = Field(default_factory=list)


_SESSIONS: dict[str, Session] = {}
_RECENT_TOPIC_FINGERPRINTS: dict[str, list[str]] = {}
MAX_RECENT_TOPIC_FINGERPRINTS = 30

QUESTION_BANK: dict[str, list[Question]] = {
    "Glow-in-the-Dark Creatures": [
        Question("What is the name of the light made by some living things, like fireflies and deep-sea animals?", [("a", "Bioluminescence"), ("b", "Photosynthesis"), ("c", "Camouflage"), ("d", "Evaporation")], "a", "Bioluminescence is light produced by living organisms through a chemical reaction."),
        Question("Why might a deep-sea creature use its glow?", [("a", "To dry off quickly"), ("b", "To attract prey or communicate"), ("c", "To make the ocean warmer"), ("d", "To turn salt into sugar")], "b", "Many glowing sea creatures use light to hunt, hide, warn others, or communicate."),
        Question("Which animal is famous for glowing to help attract a mate?", [("a", "Firefly"), ("b", "Camel"), ("c", "Koala"), ("d", "Otter")], "a", "Fireflies flash patterns of light to communicate, especially during mating season."),
        Question("Where are bioluminescent creatures most commonly found?", [("a", "Deep ocean environments"), ("b", "Inside volcanoes"), ("c", "Cloud tops"), ("d", "Dry deserts only")], "a", "The deep ocean is packed with glowing life because light is useful in dark water."),
        Question("What is one reason glow can help an animal survive?", [("a", "It replaces food"), ("b", "It can confuse predators"), ("c", "It gives the animal wings"), ("d", "It removes the need for sleep")], "b", "Some animals flash or glow in ways that distract or confuse predators long enough to escape."),
    ],
    "Ancient Inventions": [
        Question("Which ancient invention helped people lift water for farming and daily life?", [("a", "Archimedes' screw"), ("b", "Microwave oven"), ("c", "USB cable"), ("d", "Satellite dish")], "a", "Archimedes' screw is an ancient tool that moves water upward using a spiral design."),
        Question("Why was the wheel such a major invention?", [("a", "It made objects heavier"), ("b", "It helped move people and goods more easily"), ("c", "It created electricity"), ("d", "It stopped roads from getting wet")], "b", "The wheel reduced effort in transport and changed travel, trade, and machines."),
        Question("What was one key purpose of ancient aqueducts?", [("a", "Sending text messages"), ("b", "Moving water over long distances"), ("c", "Storing lightning"), ("d", "Teaching animals to swim")], "b", "Aqueducts carried water to towns, cities, baths, and farms."),
        Question("Papermaking changed learning most because it...", [("a", "made ideas easier to record and share"), ("b", "turned books into food"), ("c", "eliminated spoken language"), ("d", "made metal lighter")], "a", "Paper helped people store knowledge and spread information more widely."),
        Question("Which statement best matches many ancient inventions?", [("a", "They solved practical daily problems"), ("b", "They were built only for decoration"), ("c", "They appeared only after computers"), ("d", "They had no effect on future technology")], "a", "Many early inventions came from real needs like water, transport, farming, and building."),
    ],
    "Weird Weather": [
        Question("What causes lightning to happen?", [("a", "A build-up and discharge of electrical energy"), ("b", "Moonlight hitting clouds"), ("c", "Hot air turning into stone"), ("d", "Clouds rubbing on mountains")], "a", "Lightning is a powerful electrical discharge caused by imbalances in the atmosphere."),
        Question("A tornado is best described as...", [("a", "a rotating column of air touching the ground"), ("b", "a frozen rainbow"), ("c", "an ocean current"), ("d", "a cloud made of dust only")], "a", "Tornadoes are violently rotating columns of air that extend from thunderstorms to the ground."),
        Question("Why can hail form even when it is warm on the ground?", [("a", "Because high parts of storm clouds can be very cold"), ("b", "Because rivers throw up ice"), ("c", "Because sunlight freezes rain instantly"), ("d", "Because wind paints water white")], "a", "Strong storm clouds lift water droplets high into very cold air where they freeze into hail."),
        Question("What makes a rainbow visible?", [("a", "Sunlight bending and reflecting in water droplets"), ("b", "Clouds becoming magnetic"), ("c", "Bird wings stirring mist"), ("d", "The moon warming the rain")], "a", "Rainbows appear when light is refracted, reflected, and split into colors by droplets."),
        Question("Which weather event is usually connected to long periods with little or no rain?", [("a", "Drought"), ("b", "Blizzard"), ("c", "Monsoon"), ("d", "Thunderstorm")], "a", "A drought happens when an area goes unusually long without enough rainfall."),
    ],
    "Hidden Codes": [
        Question("A cipher is best described as...", [("a", "a way of changing a message into a coded form"), ("b", "a type of telescope"), ("c", "a musical instrument"), ("d", "a weather cloud")], "a", "A cipher changes readable text into coded text using a rule or system."),
        Question("Why were secret codes useful in history?", [("a", "They kept messages private"), ("b", "They made paper stronger"), ("c", "They prevented storms"), ("d", "They turned maps into clocks")], "a", "Codes helped keep information hidden from anyone not meant to read it."),
        Question("In a simple substitution code, what usually happens?", [("a", "One letter or symbol is replaced with another"), ("b", "Numbers melt into words"), ("c", "Messages disappear forever"), ("d", "Every sentence becomes a song")], "a", "Substitution ciphers swap one symbol for another according to a rule."),
        Question("Which skill is most useful when trying to crack a code?", [("a", "Pattern spotting"), ("b", "Sleeping very fast"), ("c", "Jumping high"), ("d", "Whispering softly")], "a", "Code-breaking often depends on noticing repeated patterns, structures, and clues."),
        Question("What is one modern use of coding ideas similar to secret messages?", [("a", "Digital security and encryption"), ("b", "Making sandwiches"), ("c", "Growing taller plants"), ("d", "Changing ocean tides")], "a", "Modern encryption protects digital messages and data from being read by the wrong people."),
    ],
    "Space Mysteries": [
        Question("Why does the Moon appear to change shape over a month?", [("a", "We see different lit portions as it orbits Earth"), ("b", "It grows and shrinks each week"), ("c", "Clouds repaint it"), ("d", "It spins only on weekends")], "a", "Moon phases happen because we see different amounts of its sunlit half from Earth."),
        Question("What is a black hole?", [("a", "A region where gravity is so strong that even light cannot escape"), ("b", "A tunnel under the sea"), ("c", "A broken star map"), ("d", "A dark spot on the Moon")], "a", "A black hole is an object or region with extremely strong gravity."),
        Question("What causes a day on Earth?", [("a", "Earth rotating on its axis"), ("b", "The Moon moving closer"), ("c", "Comets passing by"), ("d", "Clouds opening and closing")], "a", "Day and night happen because Earth spins, turning different sides toward the Sun."),
        Question("Why do stars twinkle to people standing on Earth?", [("a", "Earth's atmosphere bends their light slightly"), ("b", "Stars are blinking on purpose"), ("c", "The Sun turns them on and off"), ("d", "Satellites shake them")], "a", "Moving air in Earth's atmosphere bends starlight, making stars seem to twinkle."),
        Question("Which question is still part of the mystery of space exploration?", [("a", "Whether life exists elsewhere"), ("b", "Whether Earth has one Moon"), ("c", "Whether the Sun is a star"), ("d", "Whether planets orbit stars")], "a", "Scientists still investigate whether life exists beyond Earth."),
    ],
}

HARD_BLOCK_TERMS = {
    "sex",
    "sexual",
    "porn",
    "suicide",
    "self-harm",
    "self harm",
    "murder",
    "rape",
    "drug trafficking",
    "how to build a bomb",
}

GRAPHIC_VIOLENCE_TERMS = {
    "gore",
    "graphic violence",
    "graphic injury",
    "torture",
    "dismember",
    "behead",
}

PROFANITY_TERMS = {
    "fuck",
    "shit",
    "bitch",
    "bastard",
    "asshole",
}

CHILD_SAFE_ACTION_TOPICS = {
    "ninjago",
    "tom and jerry",
    "lego ninjago",
    "teenage mutant ninja turtles",
    "pokemon",
    "harry potter",
    "star wars",
}

MILD_ACTION_TERMS = {
    "fight",
    "fights",
    "battle",
    "battles",
    "ninja",
    "sword",
    "weapon",
    "villain",
    "enemy",
}


def _read_markdown(path: Path) -> str:
    return path.read_text(encoding="utf-8").strip()


def get_quizzo_config() -> QuizzoConfigResponse:
    suggested_topics = _get_dynamic_suggested_topics()
    return QuizzoConfigResponse(
        suggested_topics=suggested_topics,
        difficulty_levels=ALLOWED_DIFFICULTIES,
        default_difficulty=DEFAULT_DIFFICULTY,
        modes=ALLOWED_MODES,
    )


def create_quizzo_session(payload: QuizzoSessionCreateRequest) -> QuizzoSessionView:
    difficulty = payload.difficulty.lower().strip()
    if difficulty not in ALLOWED_DIFFICULTIES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported difficulty level.")
    if payload.mode not in ALLOWED_MODES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported play mode.")

    topic = payload.topic.strip()
    _validate_topic(topic)
    excluded_fingerprints = set(_RECENT_TOPIC_FINGERPRINTS.get(_normalize_text(topic), []))

    prompt_source = "openai"
    try:
        questions = _generate_questions_with_openai(topic, difficulty, excluded_fingerprints=excluded_fingerprints)
    except HTTPException:
        raise
    except (APIConnectionError, APITimeoutError, APIError, ValidationError, ValueError, IndexError) as exc:
        questions = QUESTION_BANK.get(topic)
        if questions is None:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Quiz generation is temporarily unavailable for this topic. {exc}",
            ) from exc
        prompt_source = "fallback_local_bank"
    _remember_topic_questions(topic, questions)

    session_id = secrets.token_urlsafe(12)
    session = Session(
        session_id=session_id,
        topic=topic,
        difficulty=difficulty,
        mode=payload.mode,
        prompt_source=prompt_source,
        score=0,
        position=0,
        questions=questions,
    )
    _SESSIONS[session_id] = session

    return QuizzoSessionView(
        session_id=session_id,
        topic=topic,
        difficulty=difficulty,
        mode=payload.mode,
        score=0,
        completed=False,
        current_question=_to_question_view(session),
        prompt_source=prompt_source,
    )


def answer_quizzo_question(session_id: str, option_id: str) -> QuizzoAnswerResponse:
    session = _SESSIONS.get(session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz session not found.")
    if session.position >= len(session.questions):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This quiz session is already complete.")

    question = session.questions[session.position]
    is_correct = option_id == question.correct_option_id
    if is_correct:
        session.score += 1
    session.position += 1
    completed = session.position >= len(session.questions)

    return QuizzoAnswerResponse(
        correct=is_correct,
        correct_option_id=question.correct_option_id,
        explanation=question.explanation,
        score=session.score,
        completed=completed,
        current_question=None if completed else _to_question_view(session),
    )


def build_quizzo_prompt(topic: str, difficulty: str, excluded_fingerprints: set[str]) -> str:
    prompt_template = _read_markdown(PROMPTS_DIR / "generate_quiz.md")
    guardrails = _read_markdown(SKILLS_DIR / "child_safety_guardrails.md")
    structured_output = _read_markdown(PROMPTS_DIR / "structured_output.md")
    exclusions = _format_exclusions(excluded_fingerprints)
    return (
        prompt_template.replace("{{topic}}", topic)
        .replace("{{difficulty}}", difficulty)
        .replace("{{excluded_questions}}", exclusions)
        + "\n\n"
        + structured_output
        + "\n\n"
        + guardrails
    )


def _generate_questions_with_openai(topic: str, difficulty: str, *, excluded_fingerprints: set[str]) -> list[Question]:
    settings = get_settings()
    if not settings.openai_api_key:
        raise ValueError("OpenAI API key is missing.")

    client = get_openai_client()
    prompt = build_quizzo_prompt(topic, difficulty, excluded_fingerprints)
    completion = client.beta.chat.completions.parse(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": "Generate the Quizzo quiz now."},
        ],
        response_format=LLMQuizPayload,
        **completion_parameters(),
    )

    message = completion.choices[0].message
    parsed = message.parsed
    if parsed is None:
        raise ValueError("The model did not return a structured quiz payload.")
    if parsed.refusal:
        suggestions = ", ".join(parsed.safe_alternatives[:3])
        detail = parsed.refusal
        if suggestions:
            detail = f"{detail} Try one of these instead: {suggestions}."
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=detail)

    return _validate_llm_quiz(
        parsed,
        requested_topic=topic,
        requested_difficulty=difficulty,
        excluded_fingerprints=excluded_fingerprints,
    )


def _get_dynamic_suggested_topics() -> list[QuizzoTopic]:
    try:
        return _generate_topics_with_openai()
    except (HTTPException, APIConnectionError, APITimeoutError, APIError, ValidationError, ValueError, IndexError):
        return SUGGESTED_TOPICS


def _generate_topics_with_openai() -> list[QuizzoTopic]:
    settings = get_settings()
    if not settings.openai_api_key:
        raise ValueError("OpenAI API key is missing.")

    client = get_openai_client()
    prompt = _read_markdown(PROMPTS_DIR / "generate_topics.md")
    completion = client.beta.chat.completions.parse(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": "Generate a fresh set of quirky, child-safe Quizzo topics now."},
        ],
        response_format=LLMTopicSuggestionsPayload,
        **completion_parameters(),
    )

    message = completion.choices[0].message
    parsed = message.parsed
    if parsed is None or not parsed.suggested_topics:
        raise ValueError("The model did not return suggested topics.")

    normalized_topics: list[QuizzoTopic] = []
    seen_titles: set[str] = set()
    for item in parsed.suggested_topics[:6]:
        _validate_topic(item.title)
        _validate_topic(item.summary)
        title = item.title.strip()
        normalized_title = title.lower()
        if normalized_title in seen_titles:
            continue
        seen_titles.add(normalized_title)
        normalized_topics.append(
            QuizzoTopic(
                id=_slugify(title),
                title=title,
                summary=item.summary.strip(),
            )
        )

    if not normalized_topics:
        raise ValueError("No valid suggested topics were returned.")

    return normalized_topics


def _validate_topic(topic: str) -> None:
    lowered = _normalize_text(topic)
    if any(term in lowered for term in HARD_BLOCK_TERMS):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please choose a child-safe topic without adult, violent, or otherwise unsuitable content.",
        )
    if any(term in lowered for term in GRAPHIC_VIOLENCE_TERMS):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please choose a child-safe topic without graphic or age-inappropriate violent content.",
        )
    if any(term in lowered for term in PROFANITY_TERMS):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please choose a child-safe topic without profanity or abusive language.",
        )

    if _contains_only_mild_action_content(lowered):
        return

    if _contains_disallowed_weapon_context(lowered):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please choose a child-safe topic without dangerous or instructional weapon-related content.",
        )


def _validate_llm_quiz(
    payload: LLMQuizPayload,
    *,
    requested_topic: str,
    requested_difficulty: str,
    excluded_fingerprints: set[str],
) -> list[Question]:
    if len(payload.questions) != 5:
        raise ValueError("The quiz must contain exactly five questions.")

    normalized_questions: list[Question] = []
    seen_fingerprints = set(excluded_fingerprints)
    for question in payload.questions:
        if len(question.options) != 4:
            raise ValueError("Each quiz question must contain exactly four options.")

        option_ids = [option.id for option in question.options]
        if sorted(option_ids) != ["a", "b", "c", "d"]:
            raise ValueError("Each question must use option ids a, b, c, and d.")
        if question.correct_option_id not in option_ids:
            raise ValueError("The correct option id must be one of the listed options.")

        _validate_topic(question.prompt)
        _validate_topic(question.explanation)
        for option in question.options:
            _validate_topic(option.text)

        normalized_question = Question(
            prompt=question.prompt.strip(),
            options=[(option.id, option.text.strip()) for option in question.options],
            correct_option_id=question.correct_option_id,
            explanation=question.explanation.strip(),
        )
        fingerprint = _fingerprint_quizzo_question(normalized_question)
        if fingerprint in seen_fingerprints:
            raise ValueError("The generated quiz repeated a recent question.")
        seen_fingerprints.add(fingerprint)
        normalized_questions.append(normalized_question)

    if requested_difficulty not in ALLOWED_DIFFICULTIES:
        raise ValueError("Unsupported requested difficulty level.")

    payload_topic = payload.topic.strip().lower()
    if payload_topic and requested_topic.strip().lower() not in payload_topic:
        # Inference from the model output: we allow light normalization, but reject topic drift.
        raise ValueError("The generated quiz drifted away from the requested topic.")

    return normalized_questions


def _to_question_view(session: Session) -> QuizzoQuestionView:
    question = session.questions[session.position]
    return QuizzoQuestionView(
        index=session.position + 1,
        total=len(session.questions),
        prompt=question.prompt,
        options=[QuizzoQuestionOption(id=option_id, text=text) for option_id, text in question.options],
    )


def _normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def _fingerprint_quizzo_question(question: Question) -> str:
    correct_text = dict(question.options).get(question.correct_option_id, "")
    return " | ".join(
        [
            _normalize_text(question.prompt),
            _normalize_text(correct_text),
        ]
    )


def _remember_topic_questions(topic: str, questions: list[Question]) -> None:
    topic_key = _normalize_text(topic)
    history = _RECENT_TOPIC_FINGERPRINTS.setdefault(topic_key, [])
    for question in questions:
        fingerprint = _fingerprint_quizzo_question(question)
        if fingerprint in history:
            continue
        history.append(fingerprint)
    if len(history) > MAX_RECENT_TOPIC_FINGERPRINTS:
        del history[:-MAX_RECENT_TOPIC_FINGERPRINTS]


def _format_exclusions(excluded_fingerprints: set[str]) -> str:
    if not excluded_fingerprints:
        return "- none yet"
    return "\n".join(f"- {item}" for item in sorted(excluded_fingerprints))


def _contains_only_mild_action_content(text: str) -> bool:
    if any(topic in text for topic in CHILD_SAFE_ACTION_TOPICS):
        return True

    tokens = set(re.findall(r"[a-z0-9'-]+", text))
    return any(term in tokens for term in MILD_ACTION_TERMS) and not any(
        phrase in text for phrase in GRAPHIC_VIOLENCE_TERMS.union(HARD_BLOCK_TERMS)
    )


def _contains_disallowed_weapon_context(text: str) -> bool:
    weapon_phrases = {
        "how to use a weapon",
        "how to make a weapon",
        "weapon attack",
        "gun",
        "rifle",
        "pistol",
        "bomb",
        "knife attack",
        "stabbing",
        "shooting",
    }
    return any(phrase in text for phrase in weapon_phrases)


def _slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")
