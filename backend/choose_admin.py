"""Chooses the admin. Run `python start.py admin NAME` on the computer where Postly runs.

This is the only way to become the admin: no web address can do it.
"""
import sys

from sqlalchemy import select, update

from database.connect import new_session, set_up_database
from database.tables import User


def choose_admin(username):
    """Make this person the admin, and nobody else."""
    set_up_database()
    with new_session() as db:
        user = db.scalar(select(User).where(User.username == username, User.email.is_not(None)))
        if not user:
            return f'Nobody has signed up as "{username}". Sign up on the website first. Nothing was changed.'
        db.execute(update(User).values(is_admin=False))
        user.is_admin = True
        db.commit()
    return f"{username} is now the only admin. If you're logged in, log out and in again to see the admin's buttons."


if __name__ == "__main__":
    print(choose_admin(sys.argv[1]))
