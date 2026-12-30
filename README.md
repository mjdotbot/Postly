# Postly

A blog with a post office behind it: every post is an envelope with its own engraved stamp and postmark. The backend is built with FastAPI. Sign up with an email, write posts, comment on them, search, and watch every request travel from the website to the database and back.

<div align="center">
<img src="docs/home.png" width="800" alt="The Postly home page: the newest post as an airmail envelope with a red pagoda stamp and a postmark">
</div>

| Open a post | Pick a stamp and write | Follow every request |
|---|---|---|
| ![A post about ten-minute noodles, on an envelope with a cup stamp](docs/post.png) | ![Writing a post, with nine stamps to pick from](docs/write.png) | ![The Requests panel, showing each step of a request to the API](docs/requests.png) |

## Run it

You need [Python](https://www.python.org/downloads/) 3.11 or newer. Open this folder in VS Code, then open **Terminal > New Terminal** and run:

| Windows | Mac or Linux |
|---|---|
| `python start.py` | `python3 start.py` |

The first start installs what it needs, which can take a minute. Then open http://127.0.0.1:5004. Press Ctrl+C in the terminal to stop.

FastAPI also makes a page where you can try the API by hand: http://127.0.0.1:5004/docs

## What's where

```
postly/
  frontend/             What people see: plain HTML, CSS and JavaScript, nothing to build
    js/main.js          Picks the page to show
    js/api.js           Every request to the backend
    js/pages/           One file per page: home, post, comments, write, account, how, rules, reports
    js/requests.js      The Requests panel
    js/route.js         Explains what each request did
    js/stamps.js        Stamps, postmarks and envelopes
    images/stamps/      The nine engravings, with credits in images/CREDITS.txt
  backend/              The API
    main.py             The fourteen endpoints
    schemas.py          Checks what people send (Pydantic)
    security.py         Passwords, logins and limits
    choose_admin.py     Makes one person the admin
    rules.py            Checks posts against the posting rules
    blocked_words.json  The words rules.py looks for (some are offensive)
    tests/              147 tests
  database/             What's stored
    tables.py           The six tables: users, posts, comments, logins, wrong_logins, reports
    connect.py          Opens SQLite or MySQL
    sample_posts.json   11 posts to start with
  .github/workflows/    Runs the tests on GitHub after every push
  docs/                 The pictures in this README
  EXPLAIN.md            How it all works, in plain words, with likely questions
  start.py              Installs and starts everything
```

## The API

| | Address | What it does |
|---|---|---|
| POST | `/api/signup` | Make an account and log in |
| POST | `/api/login` | Log in and get a token |
| POST | `/api/logout` | Log out (login needed) |
| GET | `/api/posts` | List posts. Add `?search=`, `?topic=`, `?author=` or `?page=` |
| GET | `/api/posts/{id}` | Read one post |
| POST | `/api/posts` | Publish a post (login needed) |
| PUT | `/api/posts/{id}` | Change your own post (login needed) |
| DELETE | `/api/posts/{id}` | Delete your own post (login needed). The admin can delete any post |
| GET | `/api/posts/{id}/comments` | Read the comments on a post |
| POST | `/api/posts/{id}/comments` | Comment on a post (login needed) |
| DELETE | `/api/comments/{id}` | Delete your own comment (login needed). The admin can delete any comment |
| POST | `/api/posts/{id}/report` | Report a post to the admin (login needed) |
| GET | `/api/reports` | See the reports (admin only) |
| DELETE | `/api/reports/{id}` | Dismiss a report and keep the post (admin only) |

## Choose the admin

Signing up never makes anyone the admin. You choose the admin on the computer where Postly runs:

1. Sign up on the website, for example as `jasim`.
2. In the terminal, run `python start.py admin jasim` (on a Mac or Linux, `python3 start.py admin jasim`).
3. Log out and in again.

There's only ever one admin: choosing someone else replaces the old one. The admin can delete any post or comment. When someone uses "Report this post", you see it under **My posts > See reported posts**, where you can keep the post or delete it.

## Use MySQL

SQLite is the default because it needs no setup. The same code runs on MySQL:

1. Create an empty database: `CREATE DATABASE postly CHARACTER SET utf8mb4;`
2. In the `backend` folder, copy `.env.example` and name the copy `.env`.
3. Remove the `#` before `DATABASE_URL` and put in your user name and password.
4. Start the app again. It makes the tables and adds the sample posts.

## Put it on GitHub

You need [Git](https://git-scm.com/downloads) installed. In VS Code:

1. Open the `postly` folder itself with **File > Open Folder**, not the folder around it.
2. Click the **Source Control** icon on the left, then **Publish to GitHub**, and sign in if it asks.
3. Choose a public or private repository named `postly`.
4. On GitHub, open the **Actions** tab. The tests start by themselves, and a green tick means they passed.

`.gitignore` keeps your database, your `.env` file and the `.venv` folder off GitHub.

## Run the tests

```
.venv\Scripts\python -m pytest --cov        (Windows)
.venv/bin/python -m pytest --cov            (Mac or Linux)
```

`--cov` shows how much of the backend code the tests run. After you put the project on GitHub, the same tests run on every push, on SQLite and on MySQL. See them under the **Actions** tab.

## Good to know

It's made to run on your own computer. Before putting it online:

- use https
- limit how many accounts one person can make
- turn on the HSTS header, which makes browsers always use https
- confirm email addresses by sending a link, because now only the form of the address is checked
- check for packages with known problems: `pip install pip-audit`, then `pip-audit -r backend/requirements.txt`
- ask someone who knows security to look at it

To change what's refused, edit `backend/blocked_words.json` and start the app again.

Student project by Jasim. Fonts: Libre Franklin and Source Serif 4, under the SIL Open Font License. Keep `frontend/images/CREDITS.txt` with the project: two of the pictures need their photographers named.
