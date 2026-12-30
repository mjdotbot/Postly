// The start of the website: draws the header and shows the right page.
// The part of the address after # picks the page, for example #/post/3.
import { logOut, me } from './api.js'
import { make } from './dom.js'
import { accountPage } from './pages/account.js'
import { homePage } from './pages/home.js'
import { howPage } from './pages/how.js'
import { postPage } from './pages/post.js'
import { reportsPage } from './pages/reports.js'
import { rulesPage } from './pages/rules.js'
import { writePage } from './pages/write.js'
import { startRequests } from './requests.js'

const main = document.querySelector('#main')

// Each address and the function that builds its page.
const PAGES = [
  [/^\/$/, homePage],
  [/^\/by\/([a-z0-9_]+)$/, homePage],
  [/^\/post\/(\d+)$/, postPage],
  [/^\/write$/, writePage],
  [/^\/edit\/(\d+)$/, writePage],
  [/^\/(login|signup)$/, accountPage],
  [/^\/how$/, howPage],
  [/^\/rules$/, rulesPage],
  [/^\/reports$/, reportsPage],
]

function drawHeader() {
  const here = location.hash.slice(1) || '/'
  const link = (address, text, look = '') => make('a', { href: '#' + address, class: look, 'aria-current': here === address ? 'page' : null }, text)
  const name = me()
  document.querySelector('#header').replaceChildren(
    make('a', { class: 'logo', href: '#/' }, make('img', { src: 'images/icon.svg', alt: '', width: 30, height: 36 }), 'Postly'),
    make('nav', { 'aria-label': 'Main' },
      link('/', 'Read'), link('/how', 'How it works'),
      name ? link('/by/' + name, 'My posts') : link('/login', 'Log in'),
      name && make('button', { onclick: async () => { await logOut(); location.hash = '#/'; drawHeader() } }, 'Log out'),
      link('/write', 'Write', 'write-link')),
  )
}

let visit = 0

async function showPage() {
  const thisVisit = ++visit
  const address = location.hash.slice(1) || '/'
  let page
  try {
    const [pattern, build] = PAGES.find(([pattern]) => pattern.test(address)) ?? []
    if (!build) throw new Error("There's no page at this address.")
    page = await build(address.match(pattern)[1])
  } catch (problem) {
    page = make('section', { class: 'lost' },
      make('h1', {}, 'Return to sender'), make('p', {}, problem.message),
      make('a', { class: 'button', href: '#/' }, 'Back to all posts'))
  }
  if (thisVisit !== visit) return  // they've already gone to another page

  const swap = () => {
    drawHeader()
    main.replaceChildren(page)
    document.title = page.dataset.title ? `${page.dataset.title} | Postly` : 'Postly'
    scrollTo({ top: 0, behavior: 'instant' })
  }
  const lessMotion = matchMedia('(prefers-reduced-motion: reduce)').matches
  if (document.startViewTransition && !lessMotion && thisVisit > 1) document.startViewTransition(swap).finished.catch(() => {})
  else swap()
  if (thisVisit > 1) main.focus({ preventScroll: true })
}

document.querySelector('.skip').addEventListener('click', (event) => { event.preventDefault(); main.focus() })
addEventListener('hashchange', showPage)
startRequests()
drawHeader()
showPage()
