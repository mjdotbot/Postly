"""The Postly API: fourteen endpoints. See them all at http://127.0.0.1:5004/docs"""
import math
import mimetypes
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from sqlalchemy import delete, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database.connect import get_db, set_up_database
from database.tables import Comment, Login, Post, Report, User, now

from .rules import check_rules
from .schemas import CommentIn, CommentOut, LogInIn, LoginOut, PostIn, PostList, PostOut, ReportIn, ReportOut, SignUpIn, Topic
from .security import check_hour_limit, check_password, current_admin, current_login, current_user, hash_password, start_login

PAGE_SIZE = 9


@asynccontextmanager
async def when_running(app):
    set_up_database()  # runs once, when the server starts
    yield


app = FastAPI(title="Postly", description="A small blog API.", lifespan=when_running)


# Sent with every answer. They tell the browser what this website may do.
SAFETY_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",  # don't guess what kind of file this is
    "X-Frame-Options": "DENY",  # no other website may show Postly inside itself
    "Referrer-Policy": "same-origin",  # don't tell other websites which page you came from
}


@app.middleware("http")
async def add_safety_headers(request, call_next):
    answer = await call_next(request)
    answer.headers.update(SAFETY_HEADERS)
    if request.url.path == "/docs":  # FastAPI's own page loads its code from another website
        del answer.headers["Content-Security-Policy"]
    if request.url.path.startswith("/api/"):
        answer.headers["Cache-Control"] = "no-store"  # never keep a copy of an answer
    return answer


# --- Accounts ---

@app.post("/api/signup", status_code=201, response_model=LoginOut)
def sign_up(sent: SignUpIn, db: Session = Depends(get_db)):
    """1. Make an account and log in."""
    check_rules(sent.username.replace("_", " "))
    user = User(username=sent.username, email=sent.email, password_hash=hash_password(sent.password))
    db.add(user)
    token = start_login(db, user)
    try:
        db.commit()
    except IntegrityError:  # both are unique, so the database refused this one
        raise HTTPException(409, "That username or email is already in use.")
    return {"username": user.username, "token": token, "is_admin": user.is_admin}


@app.post("/api/login", response_model=LoginOut)
def log_in(sent: LogInIn, db: Session = Depends(get_db)):
    """2. Log in and get a token."""
    user = db.scalar(select(User).where(User.username == sent.username))
    check_password(db, sent.username, sent.password, user)
    token = start_login(db, user)
    db.commit()
    return {"username": user.username, "token": token, "is_admin": user.is_admin}


@app.post("/api/logout", status_code=204)
def log_out(login: Login = Depends(current_login), db: Session = Depends(get_db)):
    """3. Log out. The token stops working."""
    db.delete(login)
    db.commit()


# --- Posts ---

@app.get("/api/posts", response_model=PostList)
def list_posts(
    search: str = Query("", max_length=100),
    topic: Topic | None = None,
    author: str = Query("", max_length=20),
    page: int = Query(1, ge=1, le=100000),
    db: Session = Depends(get_db),
):
    """4. List posts, newest first. Can search, and filter by topic or author."""
    found = select(Post)
    if search.strip():
        words = search.strip()
        found = found.where(or_(
            Post.title.contains(words, autoescape=True),
            Post.body.contains(words, autoescape=True),
        ))
    if topic:
        found = found.where(Post.topic == topic)
    if author:
        found = found.where(Post.author.has(username=author))

    total = db.scalar(select(func.count()).select_from(found.subquery()))
    newest_first = found.order_by(Post.created_at.desc(), Post.id.desc())
    posts = db.scalars(newest_first.offset((page - 1) * PAGE_SIZE).limit(PAGE_SIZE)).all()
    return {"posts": posts, "total": total, "pages": math.ceil(total / PAGE_SIZE)}


@app.get("/api/posts/{post_id}", response_model=PostOut)
def read_post(post_id: int, db: Session = Depends(get_db)):
    """5. Read one post."""
    return find_post(db, post_id)


@app.post("/api/posts", status_code=201, response_model=PostOut)
def write_post(sent: PostIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """6. Publish a post. Needs a login."""
    check_rules(f"{sent.title}\n{sent.body}")
    check_hour_limit(db, Post, user)
    post = Post(**sent.model_dump(), author=user)
    db.add(post)
    db.commit()
    return post


@app.put("/api/posts/{post_id}", response_model=PostOut)
def edit_post(post_id: int, sent: PostIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """7. Change your own post."""
    post = find_own_post(db, post_id, user)
    check_rules(f"{sent.title}\n{sent.body}")
    for name, value in sent.model_dump().items():
        setattr(post, name, value)
    post.updated_at = now()
    db.commit()
    return post


@app.delete("/api/posts/{post_id}", status_code=204)
def delete_post(post_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """8. Delete your own post. The admin can delete any post."""
    post = find_post(db, post_id) if user.is_admin else find_own_post(db, post_id, user)
    db.execute(delete(Report).where(Report.post_id == post.id))  # its reports and comments go too
    db.execute(delete(Comment).where(Comment.post_id == post.id))
    db.delete(post)
    db.commit()


# --- Comments ---

@app.get("/api/posts/{post_id}/comments", response_model=list[CommentOut])
def list_comments(post_id: int, db: Session = Depends(get_db)):
    """9. Read the 100 newest comments on a post."""
    find_post(db, post_id)
    return db.scalars(select(Comment).where(Comment.post_id == post_id).order_by(Comment.id.desc()).limit(100)).all()


@app.post("/api/posts/{post_id}/comments", status_code=201, response_model=CommentOut)
def write_comment(post_id: int, sent: CommentIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """10. Comment on a post. Needs a login. The posting rules count here too."""
    find_post(db, post_id)
    check_rules(sent.body)
    check_hour_limit(db, Comment, user)
    comment = Comment(post_id=post_id, body=sent.body, author=user)
    db.add(comment)
    db.commit()
    return comment


@app.delete("/api/comments/{comment_id}", status_code=204)
def delete_comment(comment_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """11. Delete your own comment. The admin can delete any comment."""
    comment = db.get(Comment, comment_id)
    if not comment:
        raise HTTPException(404, "There's no comment here. It may have been deleted.")
    if comment.author_id != user.id and not user.is_admin:
        raise HTTPException(403, "You can only delete your own comments.")
    db.delete(comment)
    db.commit()


# --- Reports ---

@app.post("/api/posts/{post_id}/report", status_code=204)
def report_post(post_id: int, sent: ReportIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """12. Tell the admin that a post breaks the rules. Needs a login."""
    post = find_post(db, post_id)
    db.add(Report(post_id=post.id, user_id=user.id, reason=sent.reason))
    try:
        db.commit()
    except IntegrityError:  # one report per person for each post
        raise HTTPException(409, "You've already reported this post.")


@app.get("/api/reports", response_model=list[ReportOut])
def list_reports(admin: User = Depends(current_admin), db: Session = Depends(get_db)):
    """13. See the 100 newest reports. Admin only."""
    return db.scalars(select(Report).order_by(Report.id.desc()).limit(100)).all()


@app.delete("/api/reports/{report_id}", status_code=204)
def dismiss_report(report_id: int, admin: User = Depends(current_admin), db: Session = Depends(get_db)):
    """14. Remove a report and keep the post. Admin only."""
    db.execute(delete(Report).where(Report.id == report_id))
    db.commit()


# --- Helpers ---

def find_post(db, post_id):
    post = db.get(Post, post_id)
    if not post:
        raise HTTPException(404, "There's no post here. It may have been deleted.")
    return post


def find_own_post(db, post_id, user):
    post = find_post(db, post_id)
    if post.author_id != user.id:
        raise HTTPException(403, "You can only change your own posts.")
    return post


# --- The website. This comes last, so the /api addresses are tried first. ---

mimetypes.add_type("text/javascript", ".js")  # some Windows computers get this wrong
app.mount("/", StaticFiles(directory=Path(__file__).parent.parent / "frontend", html=True))
