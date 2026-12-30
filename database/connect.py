"""Opens the database, makes the tables and adds the sample posts."""
import json
import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import sessionmaker

from .tables import Base, Comment, Post, User, now

HERE = Path(__file__).parent
load_dotenv(HERE.parent / "backend" / ".env")

# MySQL if DATABASE_URL is set in backend/.env, otherwise SQLite: one file, no setup.
URL = os.getenv("DATABASE_URL") or f"sqlite:///{(HERE / 'postly3.db').as_posix()}"
engine = create_engine(URL, pool_pre_ping=True)
new_session = sessionmaker(engine)

if engine.dialect.name == "sqlite":
    # MySQL always checks foreign keys. SQLite only does it when asked.
    @event.listens_for(engine, "connect")
    def check_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys = ON")


def get_db():
    """Give one request its own database session, and close it afterwards."""
    with new_session() as db:
        yield db


def set_up_database():
    """Make any missing tables. Add the sample posts if there are no users yet."""
    Base.metadata.create_all(engine)
    with new_session() as db:
        if db.scalar(select(User)) is None:
            add_sample_posts(db)
            db.commit()


def add_sample_posts(db):
    posts = json.loads((HERE / "sample_posts.json").read_text(encoding="utf-8"))
    # No password matches "no password", so nobody can log in as a sample writer.
    names = sorted({post["author"] for post in posts})
    users = {name: User(username=name, password_hash="no password") for name in names}
    for post in posts:
        days_ago = post.pop("days_ago")
        author = users[post.pop("author")]
        comments = post.pop("comments", {})  # who wrote what
        new_post = Post(**post, author=author, created_at=now() - timedelta(days=days_ago))
        db.add(new_post)
        db.flush()  # gives the post its number, which its comments need
        for hours, (name, body) in enumerate(comments.items(), start=2):
            db.add(Comment(post_id=new_post.id, author=users[name], body=body, created_at=new_post.created_at + timedelta(hours=hours)))
