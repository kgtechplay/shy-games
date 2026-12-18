from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.db.models import SchoolPack, SchoolPackQuestion
from app.db.session import session_scope
from app.game_engine.modules.fun_at_school.types import StoredPack, StoredQuestion


def _question_from_row(row: SchoolPackQuestion) -> StoredQuestion:
    options_raw = row.options or []
    options: list[tuple[str, str]] = []
    for item in options_raw:
        if isinstance(item, dict):
            options.append((str(item.get("id", "")), str(item.get("text", ""))))
        elif isinstance(item, (list, tuple)) and len(item) == 2:
            options.append((str(item[0]), str(item[1])))

    return StoredQuestion(
        id=row.id,
        subject=row.subject,
        question_type=row.question_type,  # type: ignore[arg-type]
        prompt=row.prompt,
        options=options,
        correct_option_id=row.correct_option_id,
        correct_answer_text=row.correct_answer_text,
        accepted_answers=list(row.accepted_answers or []),
        explanation=row.explanation,
    )


def _pack_from_row(row: SchoolPack) -> StoredPack:
    questions = [_question_from_row(item) for item in sorted(row.questions, key=lambda q: q.position)]
    return StoredPack(
        pack_id=row.pack_id,
        topic=row.topic,
        subject=row.subject,
        difficulty=row.difficulty,
        admin_prompt=row.admin_prompt,
        created_by=row.created_by,
        published=row.published,
        prompt_source=row.prompt_source,
        questions=questions,
        source_text=row.source_text or "",
        source_label=row.source_label or "",
        learning_content=dict(row.learning_content or {}),
        learning_images=list(row.learning_images or []),
    )


def save_pack(pack: StoredPack) -> StoredPack:
    with session_scope() as session:
        existing = session.get(SchoolPack, pack.pack_id)
        if existing is not None:
            session.delete(existing)
            session.flush()

        session.add(
            SchoolPack(
                pack_id=pack.pack_id,
                topic=pack.topic,
                subject=pack.subject,
                difficulty=pack.difficulty,
                admin_prompt=pack.admin_prompt,
                created_by=pack.created_by,
                published=pack.published,
                prompt_source=pack.prompt_source,
                source_text=pack.source_text,
                source_label=pack.source_label,
                learning_content=pack.learning_content or {},
                learning_images=pack.learning_images or [],
            )
        )

        for index, question in enumerate(pack.questions):
            question_id = question.id
            if not question_id.startswith(f"{pack.pack_id}-"):
                question_id = f"{pack.pack_id}-{question.id}"
            session.add(
                SchoolPackQuestion(
                    id=question_id,
                    pack_id=pack.pack_id,
                    position=index,
                    subject=question.subject,
                    question_type=question.question_type,
                    prompt=question.prompt,
                    options=[{"id": option_id, "text": text} for option_id, text in question.options],
                    correct_option_id=question.correct_option_id,
                    correct_answer_text=question.correct_answer_text,
                    accepted_answers=question.accepted_answers,
                    explanation=question.explanation,
                )
            )

        session.flush()
        loaded = session.scalar(
            select(SchoolPack)
            .where(SchoolPack.pack_id == pack.pack_id)
            .options(selectinload(SchoolPack.questions))
        )
        assert loaded is not None
        return _pack_from_row(loaded)


def set_pack_active(pack_id: str, active: bool) -> StoredPack | None:
    """Mark a pack Active (published=True) or Archived (published=False)."""
    with session_scope() as session:
        row = session.scalar(
            select(SchoolPack).where(SchoolPack.pack_id == pack_id).options(selectinload(SchoolPack.questions))
        )
        if row is None:
            return None
        row.published = active
        session.flush()
        return _pack_from_row(row)


def list_packs(*, include_archived: bool = False) -> list[StoredPack]:
    with session_scope() as session:
        statement = select(SchoolPack).options(selectinload(SchoolPack.questions)).order_by(SchoolPack.topic)
        if not include_archived:
            statement = statement.where(SchoolPack.published.is_(True))
        rows = session.scalars(statement).all()
        return [_pack_from_row(row) for row in rows]


def get_pack(pack_id: str) -> StoredPack | None:
    with session_scope() as session:
        row = session.scalar(
            select(SchoolPack)
            .where(SchoolPack.pack_id == pack_id)
            .options(selectinload(SchoolPack.questions))
        )
        if row is None:
            return None
        return _pack_from_row(row)
