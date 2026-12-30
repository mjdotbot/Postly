// One post: #/post/3
import { deletePost, isAdmin, listPosts, me, readPost, reportPost } from '../api.js'
import { busy, longDate, make, minutesToRead, showProblem } from '../dom.js'
import { envelope, inkOf } from '../stamps.js'
import { commentsBox } from './comments.js'
import { row } from './home.js'

export async function postPage(id) {
  const post = await readPost(id)
  const { username } = post.author
  const others = (await listPosts({ author: username }).catch(() => ({ posts: [] }))).posts.filter((other) => other.id !== post.id).slice(0, 3)

  const comments = await commentsBox(post)

  const page = make('div', { class: 'post-page' },
    make('article', {},
      make('div', { class: 'desk', style: `--ink-colour:${inkOf(post)}` },
        envelope(post, make('h1', {}, post.title),
          make('span', { class: 'byline' }, make('a', { href: `#/by/${username}` }, username),
            `${longDate(post.created_at)}, ${minutesToRead(post.body)} min read`, post.updated_at && ` (edited ${longDate(post.updated_at)})`))),
      make('div', { class: 'post-body' }, paragraphs(post.body)),
      username === me() ? ownerButtons(post) : reportBox(post)),
    comments,
    others.length > 0 && make('section', { class: 'others' }, make('h2', {}, `More from ${username}`), make('div', { class: 'list' }, others.map(row))),
  )
  page.dataset.title = post.title
  return page
}

// A blank line starts a new paragraph, and "## " at the start makes a heading.
export function paragraphs(text) {
  return text.split(/\n\s*\n/).filter((part) => part.trim()).map((part) =>
    part.startsWith('## ') ? make('h2', {}, part.slice(3)) : make('p', {}, part.trim()))
}

function ownerButtons(post) {
  const problem = make('div')
  return make('div', { class: 'owner' }, make('div', { class: 'buttons' },
    make('a', { class: 'button', href: `#/edit/${post.id}` }, 'Edit'), deleteButton(() => deletePost(post.id), problem, () => { location.hash = `#/by/${me()}` })), problem)
}

// The first click only asks. The second one deletes.
export function deleteButton(remove, problem, next) {
  const button = make('button', { class: 'button light' }, 'Delete')
  const calm = () => { delete button.dataset.sure; button.classList.remove('danger'); button.textContent = 'Delete' }
  button.addEventListener('blur', () => { if (!button.disabled) calm() })  // they went somewhere else, so ask again next time
  button.addEventListener('click', async () => {
    if (!button.dataset.sure) {
      button.dataset.sure = 'yes'
      button.classList.add('danger')
      button.textContent = 'Delete it for good?'
      return
    }
    const ready = busy(button, 'Deleting...')
    try {
      await remove()
      await next()
    } catch (error) { ready(); calm(); showProblem(problem, error.message) }
  })
  return button
}

const REASONS = ['Hate or threats', 'Sexual content', 'Private details', 'Spam', 'Something else']

function reportBox(post) {
  const problem = make('div')
  const box = make('details', { class: 'report' }, make('summary', {}, 'Report this post'))
  if (!me()) {
    box.append(make('p', {}, make('a', { href: '#/login' }, 'Log in'), ' to report a post.'))
  } else {
    box.append(make('p', {}, 'What\'s wrong with it? The admin will see your reason, but not your name.'),
      make('div', { class: 'chips' }, REASONS.map((reason) => make('button', { class: 'chip', onclick: async () => {
        try {
          await reportPost(post.id, reason)
          box.replaceChildren(make('summary', {}, 'Reported'), make('p', { class: 'done', role: 'status' }, 'Thank you. The admin can see your report.'))
        } catch (error) { showProblem(problem, error.message) }
      } }, reason))), problem)
  }
  return make('div', { class: 'owner' }, box, isAdmin() && make('div', { class: 'buttons' }, deleteButton(() => deletePost(post.id), problem, () => { location.hash = '#/' })), isAdmin() && !box.contains(problem) && problem)
}
