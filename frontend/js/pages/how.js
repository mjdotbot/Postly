// "How it works": send a real request and watch its letter travel.
import { listPosts, me, tryOut } from '../api.js'
import { drawing, make } from '../dom.js'
import { furthestStop, meaningOf, story, worked } from '../route.js'

const icon = (lines) => `<svg class="icon" viewBox="0 0 48 48" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.500" stroke-linecap="round" stroke-linejoin="round">${lines}</svg>`
const PLACES = [
  ['Website', 'frontend/', 'What you see and click', icon('<rect x="5" y="8" width="38" height="32" rx="4"/><path d="M5 17h38M11 12.500h.01M16 12.500h.01M12 25h12M12 32h20"/>')],
  ['Checks', 'backend/', 'Who sent it, is it filled in, and does it follow the rules?', icon('<path d="M24 5 40 11v12c0 10-7 17-16 20C15 40 8 33 8 23V11z"/><path d="m17 24 5 5 10-11"/>')],
  ['Database', 'database/', 'Users, posts, comments and logins, in tables', icon('<ellipse cx="24" cy="11" rx="16" ry="6"/><path d="M8 11v26c0 3.300 7.200 6 16 6s16-2.700 16-6V11M8 20c0 3.300 7.200 6 16 6s16-2.700 16-6M8 29c0 3.300 7.200 6 16 6s16-2.700 16-6"/>')],
]

export async function howPage() {
  const posts = (await listPosts().catch(() => ({ posts: [] }))).posts
  const someoneElses = posts.find((post) => post.author.username !== me())

  // Real requests. The ones that fail are meant to fail, and none of them changes a post or an account.
  const TESTS = [
    ['Read all posts', () => tryOut('GET', '/api/posts')],
    ['Search for "tea"', () => tryOut('GET', '/api/posts?search=tea')],
    ['Open a missing post', () => tryOut('GET', '/api/posts/999999')],
    ['Sign up with a short password', () => tryOut('POST', '/api/signup', { username: 'someone_new', email: 'someone@example.com', password: 'cat' })],
    ['Log in with a wrong password', () => tryOut('POST', '/api/login', { username: 'mira', password: 'a-wrong-guess' })],
    ['Post a phone number', () => tryOut('POST', '/api/posts', { title: 'Call me', body: 'My number is 555 010 0199, ring any time.', topic: 'Life', picture: 'cat', colour: 'black' })],
    someoneElses && [`Change ${someoneElses.author.username}'s post`, () => {
      const { title, body, topic, picture, colour } = someoneElses
      return tryOut('PUT', `/api/posts/${someoneElses.id}`, { title, body, topic, picture, colour })
    }],
  ].filter(Boolean)

  const letter = make('span', { class: 'letter at-0' }, drawing('<svg viewBox="0 0 60 40" aria-hidden="true"><path d="M1 1h58v38H1z" fill="#fff" stroke="#17191e" stroke-width="1.500"/><path d="m1 1 29 21L59 1M1 39l22-21M59 39 37 18" fill="none" stroke="#17191e" stroke-width="1.500"/></svg>'))
  const places = PLACES.map(([name, folder, about, svg]) => make('li', {}, drawing(svg), make('h2', {}, name), make('code', {}, folder), make('p', {}, about)))
  const steps = make('ol', { class: 'story' }, make('li', {}, 'Pick a request to send. They are real, and none of them changes a post or an account.'))
  const result = make('p', { class: 'result' })
  let run = 0

  async function play(send) {
    const thisRun = ++run
    const wait = (time) => new Promise((done) => setTimeout(done, matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : time))
    result.replaceChildren()
    letter.className = 'letter at-0'
    places.forEach((place) => { place.className = '' })
    const request = await send()
    const stop = furthestStop(request), lines = story(request)
    steps.replaceChildren()
    for (let i = 0; i <= stop; i++) {
      if (thisRun !== run) return
      letter.className = `letter at-${i}`
      await wait(i ? 700 : 150)
      if (thisRun !== run) return
      places[i].className = i === stop && !worked(request) ? 'stopped' : 'passed'
      steps.append(make('li', {}, lines[i]))
      await wait(650)
    }
    if (thisRun !== run) return
    letter.className = `letter at-0 ${worked(request) ? 'good' : 'bad'}`
    steps.append(make('li', {}, lines.at(-1)))
    result.append(make('span', { class: worked(request) ? 'status good' : 'status bad' }, `${request.status || 'None'} ${meaningOf(request.status)}`), ` in ${Math.max(1, Math.round(request.time))} ms. It's slowed down here so you can follow it.`)
  }

  const buttons = TESTS.map(([name, send]) => make('button', {
    class: 'chip', 'aria-pressed': 'false',
    onclick: (event) => { buttons.forEach((button) => button.setAttribute('aria-pressed', String(button === event.currentTarget))); play(send) },
  }, name))

  const page = make('div', {},
    make('section', { class: 'how' },
      make('div', { class: 'how-inside' },
        make('h1', {}, 'Follow a letter'),
        make('p', { class: 'about' }, 'Postly is a blog with an API behind it. Each click sends a request, like a letter. The API checks it, the database stores or finds something, and an answer comes back.'),
        make('div', { class: 'chips', role: 'group', 'aria-label': 'Requests to send' }, buttons),
        make('div', { class: 'journey' }, make('ol', { class: 'places' }, places), make('div', { class: 'road' }, letter)),
        make('div', { class: 'told', 'aria-live': 'polite' }, steps, result))),
    make('section', { class: 'facts' },
      make('h2', {}, 'The fourteen things you can ask the API'),
      make('table', {}, make('tbody', {}, [
        ['POST', '/api/signup', 'Make an account'], ['POST', '/api/login', 'Log in and get a token'], ['POST', '/api/logout', 'Log out'],
        ['GET', '/api/posts', 'List and search posts'], ['GET', '/api/posts/3', 'Read post number 3'], ['POST', '/api/posts', 'Publish a post (login needed)'],
        ['PUT', '/api/posts/3', 'Change it, if it\'s yours'], ['DELETE', '/api/posts/3', 'Delete it, if it\'s yours'],
        ['GET', '/api/posts/3/comments', 'Read its comments'], ['POST', '/api/posts/3/comments', 'Comment on it (login needed)'], ['DELETE', '/api/comments/8', 'Delete a comment, if it\'s yours'],
        ['POST', '/api/posts/3/report', 'Report it to the admin'], ['GET', '/api/reports', 'See the reports (admin only)'], ['DELETE', '/api/reports/5', 'Dismiss a report (admin only)'],
      ].map(([method, address, what]) => make('tr', {}, make('td', {}, make('span', { class: `method ${method.toLowerCase()}` }, method)), make('td', {}, make('code', {}, address)), make('td', {}, what)))))))
  page.dataset.title = 'How it works'
  return page
}
