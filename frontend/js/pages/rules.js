// The posting rules: #/rules. backend/rules.py checks the first list.
import { make } from '../dom.js'

const CHECKED = [
  ['Hate speech', 'Slurs, or attacks on people for who they are.'],
  ['Threats', 'Threatening someone, or telling them to hurt themselves.'],
  ['Sexual content', 'Pornography, or links and requests for it.'],
  ['Private details', 'Phone numbers, card numbers and email addresses, yours or anyone else\'s.'],
  ['Spam', 'More than three links, or get-rich-quick offers.'],
]
const TRUSTED = [
  ['Other people\'s work', 'Post what you wrote yourself. Quote others briefly and name them.'],
  ['Pretending to be someone', 'Don\'t write in the name of a real person or company.'],
  ['Anything illegal', 'If it\'s against the law elsewhere, it isn\'t allowed here either.'],
]
const list = (rules) => make('dl', {}, rules.map(([name, about]) => make('div', {}, make('dt', {}, name), make('dd', {}, about))))

export function rulesPage() {
  const page = make('div', { class: 'rules-page' },
    make('section', { class: 'author-top' }, make('h1', {}, 'What you can\'t post'), make('p', {}, 'Everything else is welcome, including opinions other people disagree with.')),
    make('section', { class: 'rules' },
      make('h2', {}, 'Checked before a post or comment is published'), list(CHECKED),
      make('p', { class: 'help' }, 'This check looks for words and patterns. It can miss things, and it can refuse something harmless. If that happens, it says what it found so you can reword it. Your text is kept.'),
      make('h2', {}, 'Up to you'), list(TRUSTED),
      make('h2', {}, 'Seen something bad?'),
      make('p', {}, 'Open the post and choose "Report this post" at the end. The admin reads each report, and can delete posts and comments.')))
  page.dataset.title = 'Posting rules'
  return page
}
