# Social Media Application

A small social network built with Flask. Users can sign up, share photo posts, like posts, add friends, and send each other direct messages.

## Features

- Sign up and log in with hashed passwords (Flask-Login, Flask-Bcrypt)
- Create photo posts with a caption, view all posts, and like or delete them
- Search for users and add or remove friends
- Direct messages with an inbox
- A notifications page showing recent posts from friends
- An admin panel at `/admin` for managing users, posts, and messages (Flask-Admin)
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

The database is created automatically at `instance/database.db` the first time the app runs. To use your own secret key, set it before starting the app:

```bash
export SECRET_KEY="something-long-and-random"
```

## Project structure

```
app.py          Models, forms, and routes
templates/      Jinja2 HTML templates
static/images/  Uploaded post images
migrations/     Alembic migrations (Flask-Migrate)
```

## Tech stack

Python, Flask, SQLAlchemy, SQLite, Flask-Login, Flask-WTF, Flask-Bcrypt, Flask-Admin, Jinja2, HTML/CSS

## Known limitations

This was a learning project and is not production ready. The admin panel is not protected by a login, and uploaded file names are not sanitized.
