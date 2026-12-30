// Every request to the backend goes through send(), so the Requests panel can show them all.
import { load, save } from './saved.js'

export const log = []  // every request so far, newest first
const listeners = []
export const onRequest = (listener) => listeners.push(listener)

export const me = () => load('login')?.username  // the name of the person who's logged in
export const isAdmin = () => Boolean(load('login')?.is_admin)  // only for showing buttons: the API checks this itself

async function send(method, address, body) {
  const token = load('login')?.token
  const headers = {}
  if (body) headers['Content-Type'] = 'application/json'
  if (token) headers.Authorization = `Bearer ${token}`

  const start = performance.now()
  let status = 0, answer = null
  try {
    const response = await fetch(address, { method, headers, body: body && JSON.stringify(body) })
    status = response.status
    answer = status === 204 ? null : await response.json()
  } catch {
    answer = { detail: "Postly's server didn't answer. Check that start.py is still running." }
  }

  const request = { method, address, body, status, answer, sentToken: Boolean(token), time: performance.now() - start }
  log.unshift(request)
  log.length = Math.min(log.length, 40)
  if (status === 401 && token && address !== '/api/login') save('login', null)  // the login has run out
  listeners.forEach((listener) => listener(request))
  return request
}

// Return the answer, or stop with a message people can read.
async function ask(...request) {
  const { status, answer } = await send(...request)
  if (status >= 200 && status < 300) return answer
  throw Object.assign(new Error(explain(answer)), { status })
}

const PLAIN = {
  username: 'Usernames need 3 to 20 characters: small letters, numbers or _.',
  email: 'Enter a full email address, such as name@mail.com.',
  password: 'Passwords need at least 8 characters.',
  title: 'Titles need 3 to 100 characters.',
}

export function explain(answer) {
  const detail = answer?.detail
  if (!Array.isArray(detail)) return detail || 'Something went wrong. Try again.'
  return detail.map((problem) => PLAIN[problem.loc.at(-1)] || problem.msg.replace('String', 'Your text')).join(' ')
}

// --- The fourteen endpoints ---

const logInWith = (answer) => { save('login', answer) }

export const signUp = async (username, email, password) => logInWith(await ask('POST', '/api/signup', { username, email, password }))
export const logIn = async (username, password) => logInWith(await ask('POST', '/api/login', { username, password }))
export async function logOut() {
  await send('POST', '/api/logout')
  save('login', null)
}

export function listPosts({ search, topic, author, page } = {}) {
  const query = new URLSearchParams()
  for (const [name, value] of Object.entries({ search, topic, author, page })) if (value) query.set(name, value)
  return ask('GET', '/api/posts' + (query.size ? '?' + query : ''))
}
export const readPost = (id) => ask('GET', `/api/posts/${id}`)
export const writePost = (post) => ask('POST', '/api/posts', post)
export const editPost = (id, post) => ask('PUT', `/api/posts/${id}`, post)
export const deletePost = (id) => ask('DELETE', `/api/posts/${id}`)
export const listComments = (id) => ask('GET', `/api/posts/${id}/comments`)
export const writeComment = (id, body) => ask('POST', `/api/posts/${id}/comments`, { body })
export const deleteComment = (id) => ask('DELETE', `/api/comments/${id}`)
export const reportPost = (id, reason) => ask('POST', `/api/posts/${id}/report`, { reason })
export const listReports = () => ask('GET', '/api/reports')
export const dismissReport = (id) => ask('DELETE', `/api/reports/${id}`)

// The "How it works" page sends requests that fail on purpose, so it needs the whole result.
export const tryOut = send
