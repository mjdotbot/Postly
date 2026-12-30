// The comments under a post.
import { deleteComment, isAdmin, listComments, me, writeComment } from '../api.js'
import { busy, longDate, make, showProblem } from '../dom.js'
import { save } from '../saved.js'
import { deleteButton } from './post.js'

export async function commentsBox(post) {
  const title = make('h2', { id: 'comments-title' })
  const list = make('ol', { class: 'comments' })
  const problem = make('div')

  async function showComments() {
    const comments = await listComments(post.id)
    title.textContent = comments.length === 0 ? 'No comments yet' : comments.length === 1 ? '1 comment' : comments.length === 100 ? 'The 100 newest comments' : `${comments.length} comments`
    list.replaceChildren(...comments.map(comment))
  }

  function comment({ id, body, created_at, author }) {
    const mine = author.username === me()
    return make('li', {},
      make('p', { class: 'byline' }, make('a', { href: `#/by/${author.username}` }, author.username), longDate(created_at)),
      make('p', { class: 'comment-text' }, body),
      (mine || isAdmin()) && deleteButton(() => deleteComment(id), problem, showComments))
  }

  await showComments().catch((error) => showProblem(problem, error.message))
  return make('section', { class: 'comments-box', 'aria-labelledby': 'comments-title' }, title, me() ? form(post, problem, showComments) : askToLogIn(post), problem, list)
}

function form(post, problem, showComments) {
  const text = make('textarea', { id: 'comment', rows: 3, maxlength: 1000, placeholder: `Write back to ${post.author.username === me() ? 'your readers' : post.author.username}` })
  const button = make('button', { class: 'button' }, 'Send comment')
  const form = make('form', { class: 'comment-form', novalidate: true }, make('label', { for: 'comment', class: 'hidden' }, 'Your comment'), text, button)
  form.addEventListener('submit', async (event) => {
    event.preventDefault()
    if (text.value.trim().length < 2) return showProblem(problem, 'Write something first.')
    const ready = busy(button, 'Sending...')
    showProblem(problem, '')
    try {
      await writeComment(post.id, text.value)
      text.value = ''
      await showComments()
    } catch (error) {
      showProblem(problem, error.status === 401 ? 'Your login has run out. Copy your comment, then log in again.' : error.message)
    }
    ready()
  })
  return form
}

function askToLogIn(post) {
  const comeBack = () => save('go-to', `/post/${post.id}`)
  return make('p', {}, make('a', { href: '#/login', onclick: comeBack }, 'Log in'), ' or ', make('a', { href: '#/signup', onclick: comeBack }, 'make an account'), ' to comment.')
}
