# How Postly works

Read this before you show the project to someone. Keep `backend/main.py` open next to it: it's the heart of the project.

## In one minute

"Postly is a blog with an API behind it. The API is written in Python with FastAPI. It has fourteen endpoints for accounts, posts, comments and reports. Pydantic checks everything people send, each post and comment is checked against posting rules, and the data is stored in SQL, with each post linked to the user who wrote it by a foreign key. I tested it with Pytest, and GitHub Actions runs the tests every time I push."

## Is it a website or a tool?

Both. The **website** is what people see. The **API** is the tool behind it: a program that waits for requests and answers them. The website never touches the database. It always asks the API.

| Folder | Job | Think of it as |
|---|---|---|
| `frontend/` | Shows the pages and sends requests | Someone posting a letter |
| `backend/` | Checks each request and answers it | The sorting office |
| `database/` | Stores users, posts, comments, logins and reports | The filing cabinet |

## What happens when you press Publish

1. **The website sends a request.** `writePost()` in `frontend/js/api.js` sends `POST /api/posts` with the title, text, topic and stamp (a picture and an ink colour). The login token goes along in a header.
2. **FastAPI checks who you are.** `current_user()` in `backend/security.py` looks the token up. No valid token: the answer is **401**.
3. **Pydantic checks the post.** `PostIn` in `backend/schemas.py` says a title has 3 to 100 characters, and so on. If something is wrong, the answer is **422** and names the field.
4. **The rules are checked.** `check_rules()` in `backend/rules.py` looks for things that may not be posted. If it finds any, the answer is **422** and says what it found.
5. **The post is saved.** `write_post()` in `backend/main.py` makes a `Post` and commits it, which adds a row to the `posts` table.
6. **The answer goes back:** **201** (created), with the new post in it.

To see this live, open **Requests** in the corner of the website, or the **How it works** page.

## How a comment travels

It's the same journey, with one more check at the start:

1. `writeComment()` in `frontend/js/api.js` sends `POST /api/posts/3/comments` with the text and the login token.
2. `current_user()` finds out who you are, or the answer is **401**.
3. `CommentIn` checks the length: 2 to 1,000 characters, or **422**.
4. `write_comment()` in `backend/main.py` looks for post 3. No such post: **404**.
5. `check_rules()` looks for things that may not be posted (**422**), and `check_hour_limit()` allows 30 comments an hour (**429**).
6. A row is added to the `comments` table with two foreign keys: `post_id` says which post it's on, `author_id` says who wrote it. The answer is **201**.

Anyone can read comments. Only the comment's writer or the admin can delete one. Deleting a post deletes its comments too.

## The fourteen endpoints

An endpoint is an address plus a method. The method says what you want to do: GET reads, POST adds, PUT changes, DELETE deletes.

| Endpoint | Function in main.py | Login? |
|---|---|---|
| POST /api/signup | `sign_up` | no |
| POST /api/login | `log_in` | no |
| POST /api/logout | `log_out` | yes |
| GET /api/posts | `list_posts` | no |
| GET /api/posts/{id} | `read_post` | no |
| POST /api/posts | `write_post` | yes |
| PUT /api/posts/{id} | `edit_post` | yes, and the post must be yours |
| DELETE /api/posts/{id} | `delete_post` | yes, and the post must be yours, or you're the admin |
| GET /api/posts/{id}/comments | `list_comments` | no |
| POST /api/posts/{id}/comments | `write_comment` | yes |
| DELETE /api/comments/{id} | `delete_comment` | yes, and the comment must be yours, or you're the admin |
| POST /api/posts/{id}/report | `report_post` | yes |
| GET /api/reports | `list_reports` | admin only |
| DELETE /api/reports/{id} | `dismiss_report` | admin only |

## The numbers that come back

| Number | Meaning | Example |
|---|---|---|
| 200 | OK | You read a post |
| 201 | Created | You published a post |
| 204 | Done, nothing to send back | You deleted a post |
| 401 | Not logged in | You tried to publish without a login |
| 403 | Not allowed | You tried to change someone else's post |
| 404 | Not found | The post was deleted |
| 409 | Conflict | The username or email is already used, or you've reported this post before |
| 422 | Didn't pass the checks | The title is empty, or the post has a phone number in it |
| 429 | Too many tries | You typed five wrong passwords, or wrote too many posts or comments in an hour |

## The six tables

```
users                 posts                       logins
-----                 -----                       ------
id            <-----  author_id                   id
username       \      id, title, body, topic      user_id  -----> users.id
email                 picture, colour             token_hash
password_hash         created_at, updated_at      expires_at
is_admin

comments
--------
id, body, created_at
post_id    -----> posts.id
author_id  -----> users.id

reports
-------
id, reason, created_at
post_id  -----> posts.id
user_id  -----> users.id

wrong_logins
------------
id, username, created_at
```

`author_id` is a **foreign key**: it must be the `id` of a real user. The database refuses a post whose author doesn't exist. `test_foreign_key_refuses_a_post_without_a_real_author` proves it.

The classes in `database/tables.py` describe these tables. SQLAlchemy turns them into SQL, so the same code works with SQLite and MySQL.

## The posting rules

`backend/rules.py` runs each time a post is written or edited, and for each comment. It's in the API, so nobody can get around it by skipping the website. It looks for two things:

1. **Blocked words and phrases** from `blocked_words.json`, in four groups: hate speech, threats, sexual content and spam. `simplify()` first turns the text into small letters without accents and reads lookalikes as letters, so "p0rn" is found too. Only whole words count, so "Scunthorpe" is fine.
2. **Patterns:** email addresses, phone or card numbers (10 to 19 digits), and more than three links. These use regular expressions, which describe what a piece of text looks like.

**Be honest about its limits.** It doesn't understand meaning. It misses new slang, other languages, pictures of words and insults without a blocked word. It can also refuse a harmless post, such as one that quotes a threat from a film. That's why there's also a Report button.

## Reports and the admin

Signing up never makes anyone the admin. The owner chooses the admin by running `python start.py admin NAME` on the computer where Postly runs. That runs `backend/choose_admin.py`, which sets `is_admin` for that one person and takes it from everyone else. No web address can do this, so there's nothing for a stranger to find.

Typing `/admin` gives 404: there's no such page. Even the real addresses, such as `/api/reports`, answer 401 or 403 to anyone else. And the admin never sees passwords, because they aren't stored.

Anyone who's logged in can report a post once, with a reason. `report_post()` adds a row to the `reports` table. The admin sees the reports, but not who sent them, and either dismisses one or deletes the post.

`current_admin()` in `backend/security.py` protects the admin's endpoints. It uses `current_user()` first, then checks `is_admin`. The admin can delete other people's posts and comments but can't rewrite them.

## Passwords, emails and logins

- **The email** must look like a real address, and each address can have one account. `email` isn't in any of the answers the API sends, so other people never see it. Postly doesn't send a confirmation email, so it can't tell if the address is really yours.

- **A password is never stored.** `hash_password()` turns it into a code that can't be turned back. To check a login, it scrambles what you typed the same way and compares the two codes.
- **The salt** is random text mixed in first, so two people with the same password get different codes.
- **The token** is like a cloakroom ticket. You get it when you log in and show it with each request. It works for 7 days, and logging out deletes it. The database keeps only a hash of the token.

## How Postly is protected

Each protection answers one question: what could someone try?

| What someone could try | What stops them | Where |
|---|---|---|
| Guess a password again and again | After 5 wrong tries, that username has to wait until 15 minutes after the first one | `check_password()` in security.py |
| Find out which usernames exist from the login form | An unknown name gets the same answer and the same slow password check | `check_password()` and `NOBODY` |
| Flood the site | 10 posts and 30 comments an hour for each person | `check_hour_limit()` in security.py |
| Become the admin | Signing up never does it, and no endpoint can change `is_admin`. The API checks the role on every admin request | `choose_admin.py`, `current_admin()` in security.py |
| Put code in a post or comment, so it runs in other people's browsers | Posts are added to the page as text, never as HTML. As a second lock, the safety headers only allow scripts that come from Postly itself | `make()` in dom.js, `SAFETY_HEADERS` in main.py |
| Show Postly inside a fake website and trick people into clicking | The safety headers forbid it | `SAFETY_HEADERS` |
| Type SQL into the search box | SQLAlchemy sends it as text, never as a command | `list_posts()` in main.py |
| Change or delete someone else's post | The API compares the post's owner with the logged-in user | `find_own_post()` in main.py |
| Sign up as "аdmin", with a Russian а that looks the same | Usernames can only have a to z, 0 to 9 and _ | `SignUpIn` in schemas.py |
| Send a strange, very long text to keep the server busy | Lengths are limited, and the search patterns stay fast on such text | schemas.py, rules.py |
| Guess a login token | It's made by `secrets`, Python's generator for secret values, and stops working after 7 days | `start_login()` in security.py |

`test_safety.py` tries most of these and checks that they fail.

**What isn't covered yet.** No app is unhackable. Someone could type wrong passwords on purpose to make another person wait. The limits are for each account, so someone could still make many accounts. The login token is kept in the browser's storage, where a harmful script could read it if one ever got past both locks. Emails aren't confirmed with a link. Before real users join, someone who knows security should look at it.

## The tests

A test is a small function that uses the app the way a person would and checks the answer. There are 147 checks:

- `test_accounts.py`: signing up, bad usernames, wrong passwords, logging out, logins that run out
- `test_rules.py`: posts that must be refused, and harmless posts that must get through
- `test_reports.py`: reporting, and what only the admin may do
- `test_admin.py`: nobody becomes the admin through the website
- `test_comments.py`: writing, reading and deleting comments, and all the ones that must be refused
- `test_safety.py`: too many wrong passwords or posts, the safety headers, private files and tricky text
- `test_posts.py`: writing, reading, searching, pages, editing, deleting, and all the things that must be refused

Every test starts with a fresh database of its own, so your real posts are safe. **Coverage** is the share of code lines that run during the tests.

`.github/workflows/tests.yml` tells GitHub to run the same tests after each push. This is called **continuous integration**, or CI.

## Sixteen questions you might be asked

**1. Why FastAPI?** It checks data with Pydantic, it's quick to write, and it makes the /docs page by itself.

**2. What does Pydantic do?** It describes what the data must look like. Data that doesn't fit is refused before my code runs.

**3. What is a foreign key and why use one?** A column that points to a row in another table. `posts.author_id` points to `users.id`, so every post has a real author, and I don't have to store the name in each post.

**4. How do you stop someone editing another person's post?** `find_own_post()` compares the post's `author_id` with the logged-in user's `id`. If they differ, the answer is 403. Hiding the Edit button isn't enough, because anyone can send a request without the website.

**5. How do you prevent SQL injection?** SQLAlchemy sends what people type separately from the SQL, so it's treated as text and never as a command. One test searches for `'; DROP TABLE posts; --`.

**6. What if two people pick the same username at the same moment?** The username and email columns are unique, so the database refuses the second one. `sign_up()` catches that and answers 409.

**7. What's the difference between 401 and 403?** 401: I don't know who you are. 403: I know who you are, but you can't do this.

**8. Why does the list come in pages?** Sending thousands of posts at once would be slow. The API sends 9 at a time with `offset` and `limit`.

**9. What is `Depends`?** FastAPI's way of saying "run this first". `Depends(current_user)` finds the user before the endpoint starts, and stops with 401 if there isn't one.

**10. How do you stop harmful posts?** Every post goes through `check_rules()` before it's saved. It's a word and pattern check, so it misses things. People can report what gets through, and the admin can delete it.

**11. Why does the error say "username or email" and not which one?** So a stranger can't use the sign-up form to find out who has an account with a certain email.

**12. How do you stop someone guessing a password?** Each wrong try adds a row to `wrong_logins`. With five rows in the last 15 minutes, the answer is 429, even if the next password is right. Logging in with the right password clears them.

**13. What is a Content-Security-Policy?** A header that tells the browser where scripts, styles and pictures may come from. Postly's says "only from this website". If someone did get a script into a page, the browser would refuse to run it.

**14. Can someone get admin access by typing /admin?** No. There's no such page, and hiding a page wouldn't be security anyway. The backend checks the user's role on every admin request, and the role can only be set from the server's own terminal.

**15. How are comments linked to posts?** Each comment has two foreign keys: `post_id` and `author_id`. One post can have many comments, and each comment belongs to one post. That's a one-to-many relationship.

**16. What would you improve next?** Confirm emails with a link, limit how many accounts one person can make, and use a proper search index: the search now reads through every post, which gets slow with a very large number of them.
