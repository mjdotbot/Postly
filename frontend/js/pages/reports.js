// Reported posts, for the admin: #/reports
import { deletePost, dismissReport, listReports } from '../api.js'
import { longDate, make, showProblem } from '../dom.js'
import { stamp } from '../stamps.js'
import { deleteButton } from './post.js'

export async function reportsPage() {
  const problem = make('div')
  const list = make('div', { class: 'list' })

  async function showReports() {
    const reports = await listReports()
    list.replaceChildren(...(reports.length ? reports.map(row) : [make('p', { class: 'nothing' }, 'No reports. All quiet.')]))
  }

  function row({ id, reason, created_at, post }) {
    const dismiss = make('button', { class: 'button light', onclick: async () => {
      try { await dismissReport(id); await showReports() } catch (error) { showProblem(problem, error.message) }
    } }, 'Keep the post')
    return make('div', { class: 'row' }, stamp(post), make('div', { class: 'row-text' },
      make('strong', {}, make('a', { href: `#/post/${post.id}` }, post.title)),
      make('span', { class: 'byline' }, make('span', { class: 'topic' }, reason), `by ${post.author.username}, reported ${longDate(created_at)}`),
      make('div', { class: 'buttons' }, dismiss, deleteButton(() => deletePost(post.id), problem, showReports))))
  }

  await showReports()
  const page = make('div', {}, make('section', { class: 'author-top' }, make('h1', {}, 'Reported posts'), make('p', {}, 'Read each post, then keep it or delete it.')),
    make('section', { class: 'reports' }, problem, list))
  page.dataset.title = 'Reported posts'
  return page
}
