// The home page, and the page with one person's posts (#/by/name).
import { isAdmin, listPosts, me } from '../api.js'
import { busy, intro, longDate, make, minutesToRead, showProblem } from '../dom.js'
import { envelope, inkOf, stamp, TOPICS } from '../stamps.js'

let firstVisit = true  // the postmark lands on the newest post once, not every time

export async function homePage(author) {
  const picked = { author, search: '', topic: '', page: 1 }
  const list = make('div', { class: 'list' })
  const more = make('div', { class: 'more' })
  const count = make('p', { class: 'count', role: 'status' })
  const problem = make('div')
  const lead = make('div')  // the newest post, shown large
  let latest = 0

  // Ask the API for posts that match what's picked, and show them.
  async function showPosts(addToEnd = false) {
    const thisOne = ++latest
    try {
      const found = await listPosts(picked)
      if (thisOne !== latest) return  // a newer search has started
      const everything = !author && !picked.search.trim() && !picked.topic
      let posts = found.posts
      if (!addToEnd) {
        lead.replaceChildren(everything && posts.length ? leadPost(posts[0]) : '')
        if (everything) posts = posts.slice(1)
        list.replaceChildren(...(found.total ? [] : [nothing(picked, author)]))
      }
      const rows = posts.map(row)
      if (addToEnd) rows.forEach((one) => one.classList.add('fresh'))  // a search shows its answers at once, without movement
      list.append(...rows)
      count.textContent = everything ? 'Latest posts' : found.total === 1 ? '1 post' : `${found.total} posts`
      more.replaceChildren(picked.page < found.pages ? make('button', { class: 'button light', onclick: (event) => { busy(event.currentTarget, 'Loading...'); picked.page++; showPosts(true) } }, 'Show more') : '')
      showProblem(problem, '')
    } catch (error) { showProblem(problem, error.message) }
  }

  await showPosts()
  if (firstVisit) lead.querySelector('.postmark')?.classList.add('landing')
  firstVisit = false
  const page = make('div', {},
    author ? authorTop(author) : lead,
    make('div', { class: 'columns' },
      make('section', { class: 'feed', 'aria-label': 'Posts' }, make('div', { class: 'feed-top' }, count, topicButtons(picked, showPosts)), problem, list, more),
      make('aside', { class: 'side' }, searchBox(picked, showPosts),
        make('div', { class: 'side-card' },
          make('h2', {}, 'How does a post get delivered?'),
          make('p', {}, 'Every click here sends a request to an API. Follow one to the database and back.'),
          make('a', { class: 'button light', href: '#/how' }, 'See how it works')))),
  )
  if (author) page.dataset.title = `Posts by ${author}`
  return page
}

// Clicking a post makes its stamp glide to the top of the post's page.
function link(post, look, ...children) {
  const glide = (event) => {
    document.querySelectorAll('main .stamp').forEach((other) => { other.style.viewTransitionName = '' })
    event.currentTarget.querySelector('.stamp').style.viewTransitionName = 'stamp'
  }
  return make('a', { class: look, href: `#/post/${post.id}`, style: `--ink-colour:${inkOf(post)}`, onclick: glide }, children)
}

const byline = (post) => make('span', { class: 'byline' }, `${longDate(post.created_at)}, ${minutesToRead(post.body)} min read`)

const leadPost = (post) => link(post, 'desk lead',
  envelope(post, make('strong', {}, post.title), make('span', { class: 'intro' }, intro(post.body, 190)), byline(post)))

export const row = (post) => link(post, 'row', stamp(post), make('span', { class: 'row-text' },
  make('strong', {}, post.title), make('span', { class: 'intro' }, intro(post.body)),
  make('span', { class: 'byline' }, make('b', {}, post.author.username), longDate(post.created_at), make('span', { class: 'topic' }, post.topic))))

const authorTop = (author) => make('section', { class: 'author-top' },
  make('h1', {}, author === me() ? 'Your posts' : `Posts from ${author}`),
  author === me() && make('p', {}, 'Open a post to edit or delete it.'),
  author === me() && isAdmin() && make('a', { class: 'button light', href: '#/reports' }, 'See reported posts'))

function searchBox(picked, showPosts) {
  let timer
  const search = () => { picked.search = input.value; picked.page = 1; showPosts() }
  const input = make('input', {
    id: 'search', type: 'search', maxlength: 100, placeholder: 'Try "tea" or "train"',
    oninput: () => { clearTimeout(timer); timer = setTimeout(search, 300) },  // wait until they stop typing
  })
  return make('div', { class: 'search' }, make('label', { for: 'search' }, 'Search posts'), input)
}

function topicButtons(picked, showPosts) {
  const buttons = ['', ...TOPICS].map((topic) => make('button', {
    class: 'tab', 'aria-pressed': String(topic === ''),
    onclick: (event) => {
      picked.topic = topic
      picked.page = 1
      buttons.forEach((button) => button.setAttribute('aria-pressed', String(button === event.currentTarget)))
      showPosts()
    },
  }, topic || 'All'))
  return make('div', { class: 'tabs', role: 'group', 'aria-label': 'Topic' }, buttons)
}

function nothing(picked, author) {
  const text = picked.search || picked.topic ? 'No posts match. Try another word or topic.'
    : author === me() ? "You haven't written anything yet." : `${author ?? 'Nobody'} hasn't written anything yet.`
  return make('div', { class: 'nothing' }, make('p', {}, text), make('a', { class: 'button', href: '#/write' }, 'Write a post'))
}
