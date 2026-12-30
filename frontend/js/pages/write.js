// Write a new post (#/write) or change one (#/edit/3).
import { editPost, me, readPost, writePost } from '../api.js'
import { busy, make, showProblem } from '../dom.js'
import { load, save } from '../saved.js'
import { envelope, INKS, inkOf, PICTURES, postmark, stamp, TOPICS } from '../stamps.js'

const EMPTY = { title: '', body: '', topic: 'Life', picture: 'pagoda', colour: 'carmine' }

export async function writePage(id) {
  if (!me()) {
    save('go-to', id ? `/edit/${id}` : '/write')
    return make('section', { class: 'lost' }, make('h1', {}, 'Log in to write'), make('p', {}, 'Your posts need a name on them.'),
      make('div', { class: 'buttons' }, make('a', { class: 'button', href: '#/signup' }, 'Make an account'), make('a', { class: 'button light', href: '#/login' }, 'Log in')))
  }
  // A new post starts from the saved draft, so a refresh doesn't lose it.
  const post = id ? await readPost(id) : { ...EMPTY, ...load('draft') }
  // Posts from an older version can have a stamp that's no longer printed.
  if (!PICTURES.includes(post.picture)) post.picture = EMPTY.picture
  if (!INKS[post.colour]) post.colour = EMPTY.colour
  if (id && post.author.username !== me()) throw new Error('You can only change your own posts.')

  const title = make('textarea', { id: 'title', rows: 1, maxlength: 100, placeholder: 'Title', oninput: (event) => { post.title = event.target.value.replace(/\n/g, ' '); update() } })
  const front = envelope({ ...post, author: { username: me() } }, make('label', { for: 'title', class: 'hidden' }, 'Title'), title)
  const counter = make('p', { class: 'help' })
  const problem = make('div')

  function update() {
    form.style.setProperty('--ink-colour', inkOf(post))
    front.querySelector('.stamp').replaceWith(stamp(post))
    front.querySelector('.from').lastChild.textContent = post.topic
    counter.textContent = `${post.body.trim().length.toLocaleString('en')} of 10,000 characters`
    if (!id) save('draft', { title: post.title, body: post.body, topic: post.topic, picture: post.picture, colour: post.colour })
  }

  // A row of choices, such as the topics. It works with the arrow keys.
  const choices = (field, label, names, look) => make('fieldset', { class: 'pick-' + field },
    make('legend', {}, label),
    names.map((name) => make('label', { title: name },
      make('input', { type: 'radio', name: field, value: name, checked: post[field] === name, onchange: () => { post[field] = name; update() } }),
      look(name))))

  const button = make('button', { class: 'button big' }, id ? 'Save changes' : 'Publish')
  const form = make('form', { class: 'write', novalidate: true },
    make('h1', { class: 'hidden' }, id ? 'Edit your post' : 'Write a post'),
    make('div', { class: 'desk' }, front),
    make('div', { class: 'write-inside' },
      make('div', { class: 'paper' },
        make('label', { for: 'body' }, 'Your post'),
        make('textarea', { id: 'body', rows: 10, maxlength: 10000, placeholder: 'Start writing here', 'aria-describedby': 'body-help', oninput: (event) => { post.body = event.target.value; update() } }),
        make('p', { class: 'help', id: 'body-help' }, 'Leave an empty line between paragraphs. Start a line with ## to make a heading.'), counter),
      make('div', { class: 'settings' },
        choices('picture', 'Pick a stamp from the sheet', PICTURES, (name) => make('span', { class: 'tile' }, make('span', { class: 'print', style: `--picture:url("../images/stamps/${name}.webp")` }), make('span', { class: 'hidden' }, name))),
        choices('colour', 'Ink', Object.keys(INKS), (name) => make('span', { class: 'dot', style: `background:${INKS[name]}` }, make('span', { class: 'hidden' }, name))),
        choices('topic', 'Topic', TOPICS, (name) => make('span', { class: 'chip' }, name)),
        problem, button,
        make('p', { class: 'help' }, 'Postly checks each post against the ', make('a', { href: '#/rules' }, 'posting rules'), '.'))))
  form.elements.title.value = post.title
  form.elements.body.value = post.body

  form.addEventListener('submit', async (event) => {
    event.preventDefault()
    const ready = busy(button, id ? 'Saving...' : 'Publishing...')
    showProblem(problem, '')
    const { title, body, topic, picture, colour } = post
    try {
      const saved = await (id ? editPost(id, { title, body, topic, picture, colour }) : writePost({ title, body, topic, picture, colour }))
      if (!id) {
        save('draft', null)
        await cancelStamp(front, saved)
      }
      location.hash = `#/post/${saved.id}`
    } catch (error) {
      showProblem(problem, error.status === 401 ? 'Your login has run out. Log in again. Your draft is safe.' : error.message)
      problem.scrollIntoView({ block: 'nearest' })
      ready()
    }
  })
  update()
  form.dataset.title = id ? 'Edit your post' : 'Write a post'
  return form
}

// After publishing, the postmark lands on the stamp. Skipped for people who want less motion.
function cancelStamp(front, saved) {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return
  scrollTo({ top: 0, behavior: 'smooth' })
  const mark = postmark(saved.created_at)
  mark.classList.add('landing')
  front.querySelector('.postage').append(mark)
  return new Promise((done) => setTimeout(done, 1100))
}
