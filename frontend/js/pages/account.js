// Log in and sign up: #/login and #/signup
import { logIn, signUp } from '../api.js'
import { busy, make, showProblem } from '../dom.js'
import { load, save } from '../saved.js'
import { stamp } from '../stamps.js'

export function accountPage(kind) {
  const isNew = kind === 'signup'
  const problem = make('div')
  const button = make('button', { class: 'button big' }, isNew ? 'Make my account' : 'Log in')
  const form = make('form', { class: 'account-form', novalidate: true },
    make('h1', {}, isNew ? 'Join Postly' : 'Welcome back'),
    make('label', { for: 'username' }, 'Username'),
    make('input', { id: 'username', maxlength: 20, autocomplete: 'username', autocapitalize: 'none', spellcheck: 'false' }),
    isNew && make('p', { class: 'help' }, 'Everyone can see this. Use 3 to 20 small letters, numbers or _.'),
    isNew && make('label', { for: 'email' }, 'Email'),
    isNew && make('input', { id: 'email', type: 'email', maxlength: 254, autocomplete: 'email' }),
    isNew && make('p', { class: 'help' }, 'Only for your account. It\'s never shown to anyone.'),
    make('label', { for: 'password' }, 'Password'),
    make('input', { id: 'password', type: 'password', maxlength: 100, autocomplete: isNew ? 'new-password' : 'current-password' }),
    isNew && make('p', { class: 'help' }, 'At least 8 characters.'),
    problem,
    isNew && make('p', { class: 'help' }, 'By joining, you agree to follow ', make('a', { href: '#/rules', target: '_blank' }, 'the rules'), ' and are responsible for what you post.'),
    button,
    make('p', {}, isNew ? 'Already have an account? ' : 'New here? ', make('a', { href: isNew ? '#/login' : '#/signup' }, isNew ? 'Log in' : 'Make an account')))

  form.addEventListener('submit', async (event) => {
    event.preventDefault()
    const ready = busy(button, isNew ? 'Making your account...' : 'Logging in...')
    showProblem(problem, '')
    try {
      const username = form.elements.username.value.trim().toLowerCase()
      const password = form.elements.password.value
      if (isNew) await signUp(username, form.elements.email.value.trim(), password)
      else await logIn(username, password)
      const next = load('go-to') || '/'  // back to where they wanted to go
      save('go-to', null)
      location.hash = '#' + next
    } catch (error) {
      showProblem(problem, error.message)
      ready()
    }
  })
  const page = make('section', { class: 'account' }, form, make('div', { class: 'fan' },
    [['pagoda', 'carmine'], ['dahlia', 'violet'], ['cat', 'sepia']].map(([picture, colour]) => stamp({ picture, colour }))))
  page.dataset.title = isNew ? 'Join' : 'Log in'
  return page
}
