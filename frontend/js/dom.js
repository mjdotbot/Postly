// Small helpers for building the page.

// make('a', { href: '#/' }, 'Home') builds <a href="#/">Home</a>.
// Text is always added as text, never as HTML, so a post can't run code on the page.
export function make(tag, options = {}, ...children) {
  const element = document.createElement(tag)
  for (const [name, value] of Object.entries(options)) {
    if (name.startsWith('on')) element.addEventListener(name.slice(2), value)
    else if (name === 'style') element.style.cssText = value  // the safety headers block style attributes
    else if (value === true) element.setAttribute(name, '')
    else if (value !== false && value != null) element.setAttribute(name, value)
  }
  element.append(...children.flat().filter((child) => child != null && child !== false))
  return element
}

// Only for our own drawings. Never pass anything a person typed to this.
export function drawing(svg) {
  const holder = document.createElement('template')
  holder.innerHTML = svg.trim()
  return holder.content.firstChild
}

// While a request is on its way, the button says so and can't be pressed twice.
// Returns a function that puts the button back.
export function busy(button, text) {
  const before = button.textContent
  button.disabled = true
  button.textContent = text
  return () => { button.disabled = false; button.textContent = before }
}

export function showProblem(place, message) {
  place.replaceChildren(message ? make('p', { class: 'problem', role: 'alert' }, message) : '')
}

// The API's times are in UTC. The Z tells the browser so.
export const dateOf = (time) => new Date(time + 'Z')
export const longDate = (time) => dateOf(time).toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric' })

// People read about 200 words a minute.
export const minutesToRead = (text) => Math.max(1, Math.round(text.split(/\s+/).length / 200))

// The first words of a post, for the lists.
export function intro(text, length = 150) {
  const first = text.split(/\n\s*\n/).find((part) => !part.startsWith('## ')) ?? ''
  return first.length <= length ? first : first.slice(0, length).replace(/\s+\S*$/, '') + '...'
}
