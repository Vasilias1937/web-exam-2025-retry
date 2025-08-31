# Online Recipe Sharing Platform

A Flask-based web app for sharing recipes, reviews and ratings.

## Quickstart

1. Create virtualenv and install deps:

```bash
python -m venv .venv
. .venv/Scripts/activate  # Windows PowerShell: . .venv/Scripts/Activate.ps1
pip install -r requirements.txt
```

2. Configure environment variables by copying `.env.example` to `.env` and filling values.

3. Initialize DB (if needed for migrations):
```bash
flask --app run.py db init
flask --app run.py db migrate -m "init"
flask --app run.py db upgrade
```

4. Run:
```bash
flask --app run.py --debug run
```

## Tech
- Flask, SQLAlchemy, Flask-Login, Flask-Migrate
- EasyMDE (to be added) for Markdown editing
- Bleach for sanitization 