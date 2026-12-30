"""Passwords, logins and limits."""
import hashlib
import hmac
import secrets
from datetime import timedelta

from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer
from sqlalchemy import delete, func, select

from database.connect import get_db
from database.tables import Comment, Login, Post, WrongLogin, now

LOGIN_LASTS = timedelta(days=7)
MAX_WRONG_LOGINS = 5  # for one username, in WRONG_LOGINS_LAST
WRONG_LOGINS_LAST = timedelta(minutes=15)
MAX_AN_HOUR = {Post: 10, Comment: 30}  # for one person
NOBODY = "no salt$no password"  # compared with when the username doesn't exist
read_token = HTTPBearer(auto_error=False)  # reads the "Authorization: Bearer <token>" header


def scramble(password, salt):
    """Turn a password into a code that can't be turned back."""
    return hashlib.scrypt(password.encode(), salt=salt.encode(), n=2**14, r=8, p=1).hex()


def hash_password(password):
    """The salt is random, so two people with the same password get different codes."""
    salt = secrets.token_hex(16)
    return f"{salt}${scramble(password, salt)}"


def password_matches(password, password_hash):
    salt, _, code = password_hash.partition("$")
    return hmac.compare_digest(scramble(password, salt), code)


def check_password(db, username, password, user):
    """Stop with 401 if the password is wrong, or 429 after too many wrong ones."""
    db.execute(delete(WrongLogin).where(WrongLogin.created_at < now() - WRONG_LOGINS_LAST))
    this_name = WrongLogin.username == username
    if db.scalar(select(func.count()).select_from(WrongLogin).where(this_name)) >= MAX_WRONG_LOGINS:
        raise HTTPException(429, "Too many wrong passwords. Wait 15 minutes, then try again.")
    # An unknown username takes the same time and gets the same answer as a wrong password.
    if not password_matches(password, user.password_hash if user else NOBODY):
        db.add(WrongLogin(username=username))
        db.commit()
        raise HTTPException(401, "Wrong username or password.")
    db.execute(delete(WrongLogin).where(this_name))


def check_hour_limit(db, table, user):
    """Stop with 429 if this person has written too many posts or comments in the last hour."""
    last_hour = table.created_at > now() - timedelta(hours=1)
    written = db.scalar(select(func.count()).select_from(table).where(table.author_id == user.id, last_hour))
    if written >= MAX_AN_HOUR[table]:
        raise HTTPException(429, f"That's {MAX_AN_HOUR[table]} {table.__tablename__} in an hour, which is the most. Try again later.")


def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


def start_login(db, user):
    """Make a random token. The browser keeps the token, the database keeps only its hash."""
    token = secrets.token_urlsafe(32)
    db.add(Login(user=user, token_hash=hash_token(token), expires_at=now() + LOGIN_LASTS))
    return token


def current_login(sent=Depends(read_token), db=Depends(get_db)):
    """Find out who is asking. Endpoints that need a login depend on this."""
    login = sent and db.scalar(select(Login).where(Login.token_hash == hash_token(sent.credentials)))
    if not login or login.expires_at < now():
        raise HTTPException(401, "Please log in first.")
    return login


def current_user(login=Depends(current_login)):
    return login.user


def current_admin(user=Depends(current_user)):
    if not user.is_admin:
        raise HTTPException(403, "Only the admin can do this.")
    return user
