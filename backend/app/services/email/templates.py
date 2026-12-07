from __future__ import annotations

from dataclasses import dataclass

from app.schemas.email import EmailContentKind


@dataclass(frozen=True)
class EmailTemplate:
    subject: str
    text_body: str
    html_body: str | None = None


class EmailTemplateNotReadyError(RuntimeError):
    """Raised when a named content kind does not have a finished template yet."""


def _render(template: str, context: dict[str, str]) -> str:
    rendered = template
    for key, value in context.items():
        rendered = rendered.replace(f"{{{{{key}}}}}", value)
    return rendered


# Starter templates. Expand or replace these as product content is identified.
_TEMPLATES: dict[EmailContentKind, EmailTemplate] = {
    EmailContentKind.WELCOME: EmailTemplate(
        subject="Welcome to Shy Games",
        text_body=(
            "Hi {{display_name}},\n\n"
            "Welcome to Shy Games. Your adventure hub is ready when you are.\n\n"
            "— The Shy Games team\n"
        ),
        html_body=(
            "<p>Hi {{display_name}},</p>"
            "<p>Welcome to <strong>Shy Games</strong>. Your adventure hub is ready when you are.</p>"
            "<p>— The Shy Games team</p>"
        ),
    ),
    EmailContentKind.CREDENTIALS: EmailTemplate(
        subject="Your Shy Games login details",
        text_body=(
            "Hi {{display_name}},\n\n"
            "Here are your Shy Games login details:\n"
            "Login ID: {{login_id}}\n"
            "Temporary password: {{temporary_password}}\n\n"
            "Please change your password after your first login if asked.\n\n"
            "— The Shy Games team\n"
        ),
    ),
    EmailContentKind.GAME_SUMMARY: EmailTemplate(
        subject="Your Shy Games play summary",
        text_body=(
            "Hi {{display_name}},\n\n"
            "Here is a quick summary from {{game_name}}:\n"
            "{{summary}}\n\n"
            "Keep exploring in the hub!\n\n"
            "— The Shy Games team\n"
        ),
    ),
    EmailContentKind.ADMIN_ALERT: EmailTemplate(
        subject="[Shy Games] {{alert_title}}",
        text_body="{{alert_body}}\n",
    ),
}


def render_content_template(
    content_kind: EmailContentKind,
    context: dict[str, str],
) -> EmailTemplate:
    if content_kind == EmailContentKind.CUSTOM:
        raise EmailTemplateNotReadyError(
            "CUSTOM content must be sent with an explicit subject and body via the raw send API."
        )

    template = _TEMPLATES.get(content_kind)
    if template is None:
        raise EmailTemplateNotReadyError(
            f"No email template is registered yet for content kind '{content_kind.value}'."
        )

    return EmailTemplate(
        subject=_render(template.subject, context),
        text_body=_render(template.text_body, context),
        html_body=_render(template.html_body, context) if template.html_body else None,
    )


def list_supported_content_kinds() -> list[EmailContentKind]:
    return [EmailContentKind.CUSTOM, *_TEMPLATES.keys()]
