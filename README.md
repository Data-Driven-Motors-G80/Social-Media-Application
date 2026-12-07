# Social Media Application

A small social network built with Flask. Users can sign up, share photo posts, like posts, add friends, and send each other direct messages.

## Features

- Sign up and log in with hashed passwords (Flask-Login, Flask-Bcrypt)
- Create photo posts with a caption, view all posts, and like or delete them
- Search for users and add or remove friends
- Direct messages with an inbox
- A notifications page showing recent posts from friends
- An admin panel at `/admin` for managing users, posts, and messages (Flask-Admin), restricted to usernames listed in `ADMIN_USERNAMES`
- SQLite database through Flask-SQLAlchemy, with Flask-Migrate set up for schema changes

## Run it locally

Requires Python 3.10 or newer.

```bash
git clone https://github.com/Data-Driven-Motors-G80/Social-Media-Application.git
cd Social-Media-Application
python -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Then open http://localhost:5000 and register an account.

The database is created automatically at `instance/database.db` the first time the app runs.

## Configuration

Set these environment variables before starting the app:

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Signs login sessions. If unset, a random key is generated at startup (the app stays safe, but everyone is signed out on each restart). |
| `ADMIN_USERNAMES` | Comma-separated usernames allowed to open `/admin`, for example `alice,bob`. If unset, nobody can use the admin panel. |
| `FLASK_DEBUG` | Set to `1` for local development only. Flask's debugger allows remote code execution, so it is off by default. |

```bash
export SECRET_KEY="something-long-and-random"
export ADMIN_USERNAMES="your_username"
python app.py
```

## Security

- The admin panel requires a logged-in user listed in `ADMIN_USERNAMES`, and password hashes are never shown in it.
- Uploads must be JPG, PNG or GIF, are limited to 5 MB, and are stored under random names, so a crafted file name cannot overwrite files or escape the upload folder.
- Creating posts and sending messages require login, and only a post's author (or an admin) can delete it.
- Passwords are hashed with bcrypt, and forms are CSRF-protected.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

The tests in `tests/test_security.py` cover admin access, upload handling, post ownership and login checks.

## Project structure

```
app.py          Models, forms, and routes
tests/          Security regression tests (pytest)
templates/      Jinja2 HTML templates
static/images/  Uploaded post images
migrations/     Alembic migrations (Flask-Migrate)
```

## Tech stack

Python, Flask, SQLAlchemy, SQLite, Flask-Login, Flask-WTF, Flask-Bcrypt, Flask-Admin, Jinja2, HTML/CSS

## Known limitations

This is a learning project, so it is not production ready: it uses SQLite and Flask's built-in server, has no rate limiting on login, and stores uploads on the local disk.

## License

MIT. See [LICENSE](LICENSE).
