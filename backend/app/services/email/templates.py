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
    EmailContentKind.ACCOUNT_APPROVED: EmailTemplate(
        subject="Your Shy Games account is ready",
        text_body=(
            "Hi {{display_name}},\n\n"
            "Good news - your Shy Games account has been approved and set up successfully.\n\n"
            "Username: {{login_id}}\n"
            "Sign in here: {{login_url}}\n\n"
            "Use the password you chose when you signed up. You can change it any time "
            "from the Change Password option after you sign in.\n\n"
            "Have fun playing!\n"
            "— The Shy Games team\n"
        ),
        html_body=(
            "<p>Hi {{display_name}},</p>"
            "<p>Good news - your <strong>Shy Games</strong> account has been approved and set up successfully.</p>"
            "<p>Username: <strong>{{login_id}}</strong><br>"
            "Sign in here: <a href=\"{{login_url}}\">{{login_url}}</a></p>"
            "<p>Use the password you chose when you signed up. You can change it any time "
            "from the Change Password option after you sign in.</p>"
            "<p>Have fun playing!<br>— The Shy Games team</p>"
        ),
    ),
    EmailContentKind.PASSWORD_RESET: EmailTemplate(
        subject="Your Shy Games password was reset",
        text_body=(
            "Hi {{display_name}},\n\n"
            "We received a request to reset the password for your Shy Games account "
            "({{login_id}}).\n\n"
            "Your new temporary password is: {{temporary_password}}\n\n"
            "Sign in here: {{login_url}}\n"
            "After signing in, use Change Password to choose a password of your own.\n\n"
            "If you did not ask for this, please tell the Shy Games admin.\n\n"
            "— The Shy Games team\n"
        ),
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
