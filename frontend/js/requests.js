// The Requests panel: every request the website has sent, live.
import { log, onRequest } from './api.js'
import { make } from './dom.js'
import { furthestStop, meaningOf, STOPS, story, tidy, worked } from './route.js'

export function startRequests() {
  const list = make('ol')
  const number = make('b', {}, '0')
  const button = make('button', { class: 'requests-button', 'aria-expanded': 'false', 'aria-controls': 'requests-panel' }, 'Requests ', number)
  const panel = make('aside', { id: 'requests-panel', class: 'requests-panel', 'aria-label': 'Requests', hidden: true },
    make('header', {}, make('h2', {}, 'Requests'), make('button', { class: 'close', onclick: () => open(false) }, 'Close')),
    make('p', {}, 'What the website asks the API as you click around. Open one to see what happened.'), list)
  let total = 0

  function open(show) {
    panel.hidden = !show
    button.setAttribute('aria-expanded', String(show))
    document.body.classList.toggle('panel-open', show)
    if (show) panel.querySelector('.close').focus()
    else button.focus()
  }
  button.addEventListener('click', () => open(panel.hidden))
  panel.addEventListener('keydown', (event) => { if (event.key === 'Escape') open(false) })

  onRequest((request) => {
    number.textContent = ++total
    button.classList.remove('bump')
    void button.offsetWidth
    button.classList.add('bump')
    list.prepend(row(request))
    while (list.children.length > log.length) list.lastChild.remove()
  })
  document.querySelector('#requests').append(button, panel)
}

function row(request) {
  const stop = furthestStop(request)
  return make('li', {}, make('details', {},
    make('summary', {},
      make('span', { class: `method ${request.method.toLowerCase()}` }, request.method), make('code', {}, decodeURIComponent(request.address)),
      make('span', { class: worked(request) ? 'status good' : 'status bad' }, `${request.status || 'None'} ${meaningOf(request.status)}`),
      make('span', { class: 'time' }, `${Math.max(1, Math.round(request.time))} ms`),
      make('span', { class: 'track', 'aria-hidden': 'true' }, STOPS.map((name, i) => make('i', { class: i < stop || (i === stop && worked(request)) ? 'good' : i === stop ? 'bad' : '' }, name)))),
    make('ol', { class: 'story' }, story(request).map((step) => make('li', {}, step))),
    request.body && [make('h3', {}, 'Sent'), make('pre', {}, JSON.stringify(tidy(request.body), null, 2))],
    request.answer && [make('h3', {}, 'Came back'), make('pre', {}, JSON.stringify(tidy(request.answer), null, 2))]))
}
