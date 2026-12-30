// The route a request takes: page, checks, database and back.
// The Requests panel and the "How it works" page both use this.
import { explain } from './api.js'

export const STOPS = ['Website', 'Checks', 'Database']

// What each endpoint does. "code" is the function in backend/main.py.
const ENDPOINTS = [
  ['POST', /^\/api\/signup$/, { code: 'sign_up', job: 'adds a row to the users table', table: 'users' }],
  ['POST', /^\/api\/login$/, { code: 'log_in', job: 'looks up the user and compares the scrambled password', table: 'users' }],
  ['POST', /^\/api\/logout$/, { code: 'log_out', job: 'deletes the login, so its token stops working', table: 'logins' }],
  ['GET', /^\/api\/posts(\?|$)/, { code: 'list_posts', job: 'finds the posts that match, newest first', table: 'posts' }],
  ['GET', /^\/api\/posts\/\d+$/, { code: 'read_post', job: 'finds the post with this number', table: 'posts' }],
  ['POST', /^\/api\/posts$/, { code: 'write_post', job: "adds a row to the posts table, with the writer's number on it", table: 'posts' }],
  ['PUT', /^\/api\/posts\/\d+$/, { code: 'edit_post', job: 'finds the post, checks whose it is, and changes the row', table: 'posts' }],
  ['GET', /^\/api\/posts\/\d+\/comments$/, { code: 'list_comments', job: 'finds the comments on this post, newest first', table: 'comments' }],
  ['POST', /^\/api\/posts\/\d+\/comments$/, { code: 'write_comment', job: "adds a row to the comments table, with the post's number and the writer's number on it", table: 'comments' }],
  ['DELETE', /^\/api\/comments\/\d+$/, { code: 'delete_comment', job: 'finds the comment, checks whose it is, and deletes the row', table: 'comments' }],
  ['POST', /^\/api\/posts\/\d+\/report$/, { code: 'report_post', job: 'adds a row to the reports table, for the admin to look at', table: 'reports' }],
  ['GET', /^\/api\/reports$/, { code: 'list_reports', job: 'finds the newest reports, for the admin only', table: 'reports' }],
  ['DELETE', /^\/api\/reports\/\d+$/, { code: 'dismiss_report', job: 'deletes the report and keeps the post', table: 'reports' }],
  ['DELETE', /^\/api\/posts\/\d+$/, { code: 'delete_post', job: 'finds the post, checks whose it is, and deletes the row', table: 'posts' }],
]
export const endpointOf = (request) => ENDPOINTS.find(([method, pattern]) => method === request.method && pattern.test(request.address))[2]

const MEANINGS = {
  0: 'No answer', 200: 'OK', 201: 'Created', 204: 'Done, nothing to send back', 401: 'Not logged in', 403: 'Not allowed',
  404: 'Not found', 409: 'Already taken', 429: 'Too many tries', 422: "Didn't pass the checks", 500: 'The server broke',
}
export const meaningOf = (status) => MEANINGS[status] ?? 'Something went wrong'
export const worked = (request) => request.status >= 200 && request.status < 300

// How far the request got: 0 the website, 1 the checks, 2 the database.
export function furthestStop(request) {
  if (request.status === 0) return 0
  if (request.status === 422) return 1
  // Without a token there's nothing to look up. With one, the database is asked if it's real.
  if (request.status === 401 && !request.sentToken && request.address !== '/api/login') return 1
  return 2
}

// What happened at each stop, in words.
export function story(request) {
  const { code, job, table } = endpointOf(request)
  const steps = [`The website sends ${request.method} ${request.address}${request.sentToken ? ', with your login token' : ''}.`]
  const stop = furthestStop(request)
  if (stop === 0) return [...steps, explain(request.answer)]
  if (stop === 1) return [...steps, `The API stops it here: ${explain(request.answer)}`, `The answer is ${request.status}. Nothing was saved.`]
  steps.push('The API checks that everything is filled in properly and follows the rules.')
  steps.push(worked(request) ? `${code}() ${job}.` : `${code}() looks in the ${table} table and stops: ${explain(request.answer)}`)
  steps.push(`The answer is ${request.status}, which means "${meaningOf(request.status)}".`)
  return steps
}

// Hide secrets and shorten long text, so it's safe and easy to show on the page.
export function tidy(data) {
  if (Array.isArray(data)) return data.length > 2 ? [...data.slice(0, 1).map(tidy), `and ${data.length - 1} more`] : data.map(tidy)
  if (data && typeof data === 'object') {
    return Object.fromEntries(Object.entries(data).filter(([name]) => name !== 'input').map(([name, value]) => [name, ['password', 'token', 'email'].includes(name) ? '(hidden)' : tidy(value)]))
  }
  return typeof data === 'string' && data.length > 90 ? data.slice(0, 90) + '...' : data
}
