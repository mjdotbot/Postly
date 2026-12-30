"""The shape of the data going in and out. Pydantic checks it before our code runs.

If something doesn't fit, FastAPI answers 422 and says which field was wrong.
"""
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, StringConstraints

Topic = Literal["Travel", "Food", "Tech", "Nature", "Music", "Life"]
Picture = Literal["pagoda", "mountain", "rocket", "cup", "dahlia", "record", "cat", "raccoon", "moon"]
Colour = Literal["carmine", "prussian", "green", "sepia", "violet", "black"]


# A valid email address, in small letters, so Asha@mail.com and asha@mail.com count as one
Email = Annotated[EmailStr, AfterValidator(str.lower)]

Reason = Literal["Hate or threats", "Sexual content", "Private details", "Spam", "Something else"]


def text(shortest, longest):
    """Text with spaces trimmed off both ends, then checked for length."""
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=shortest, max_length=longest)]


# --- What people send ---

class SignUpIn(BaseModel):
    username: str = Field(pattern=r"^[a-z0-9_]{3,20}$")  # small letters, numbers and _
    email: Email
    password: str = Field(min_length=8, max_length=100)


class LogInIn(BaseModel):
    username: str = Field(max_length=20)
    password: str = Field(max_length=100)


class PostIn(BaseModel):
    title: text(3, 100)
    body: text(20, 10000)
    topic: Topic
    picture: Picture
    colour: Colour


class CommentIn(BaseModel):
    body: text(2, 1000)


class ReportIn(BaseModel):
    reason: Reason


# --- What the API sends back ---

class LoginOut(BaseModel):
    username: str
    token: str
    is_admin: bool


class AuthorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)  # lets Pydantic read a database row
    username: str  # only the name: the email and password hash can never slip out


class PostOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    body: str
    topic: str
    picture: str
    colour: str
    created_at: datetime
    updated_at: datetime | None
    author: AuthorOut


class PostList(BaseModel):
    posts: list[PostOut]
    total: int  # how many posts match, on all pages together
    pages: int


class CommentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    body: str
    created_at: datetime
    author: AuthorOut


class ReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    reason: str
    created_at: datetime
    post: PostOut  # who sent the report isn't included
