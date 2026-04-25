# Backend Setup

## Create the virtual environment

Run this after installing Python 3.11 or 3.12:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Notes

- `requirements.txt` includes FastAPI, PostgreSQL access, auth helpers, migrations, testing, and the OpenAI SDK.
- `.env` is meant for local development only.
- `.env.example` is the safe template to share or commit.
