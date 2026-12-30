"""The six database tables. They work the same in SQLite and MySQL."""
from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def now():
    """The time in UTC. The time zone is taken off because databases store times without one."""
    return datetime.now(UTC).replace(tzinfo=None, microsecond=0)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(20), unique=True)
    email: Mapped[str | None] = mapped_column(String(254), unique=True)  # private. Empty only for the sample writers
    password_hash: Mapped[str] = mapped_column(String(200))  # the scrambled password, never the real one
    is_admin: Mapped[bool] = mapped_column(default=False)  # chosen with `python start.py admin NAME`, never by signing up


class Post(Base):
    __tablename__ = "posts"
    id: Mapped[int] = mapped_column(primary_key=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)  # links the post to a user
    title: Mapped[str] = mapped_column(String(100))
    body: Mapped[str] = mapped_column(Text)
    topic: Mapped[str] = mapped_column(String(20), index=True)
    picture: Mapped[str] = mapped_column(String(20))  # the engraving on the stamp
    colour: Mapped[str] = mapped_column(String(20))  # the ink the stamp is printed in
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime)  # empty until the post is edited
    author: Mapped[User] = relationship()


class Comment(Base):
    """What someone wrote under a post."""
    __tablename__ = "comments"
    id: Mapped[int] = mapped_column(primary_key=True)
    post_id: Mapped[int] = mapped_column(ForeignKey("posts.id"))
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    author: Mapped[User] = relationship()


class Login(Base):
    """One row for each time someone is logged in. Logging out deletes the row."""
    __tablename__ = "logins"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    user: Mapped[User] = relationship()


class WrongLogin(Base):
    """One row for each wrong password. Too many of them pause logging in for that username."""
    __tablename__ = "wrong_logins"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(20), index=True)  # what was typed, so it may not be a real user
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Report(Base):
    """Someone telling the admin that a post breaks the rules."""
    __tablename__ = "reports"
    __table_args__ = (UniqueConstraint("post_id", "user_id"),)  # one report per person for each post
    id: Mapped[int] = mapped_column(primary_key=True)
    post_id: Mapped[int] = mapped_column(ForeignKey("posts.id"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    reason: Mapped[str] = mapped_column(String(30))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    post: Mapped[Post] = relationship()
