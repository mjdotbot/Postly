// Things the browser remembers. If storage is blocked, they last until the page is closed.
const memory = {}

export function load(name) {
  try { return JSON.parse(localStorage.getItem('postly-' + name)) ?? memory[name] ?? null } catch { return memory[name] ?? null }
}

export function save(name, value) {
  memory[name] = value
  try {
    if (value === null) localStorage.removeItem('postly-' + name)
    else localStorage.setItem('postly-' + name, JSON.stringify(value))
  } catch { /* storage is blocked, so memory has to do */ }
}
