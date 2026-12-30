// The postage: stamps, postmarks and envelopes.
import { drawing, dateOf, make, minutesToRead } from './dom.js'

export const TOPICS = ['Travel', 'Food', 'Tech', 'Nature', 'Music', 'Life']

// The engravings are in images/stamps. Each is only lines, so it can be printed in any ink.
export const PICTURES = ['pagoda', 'mountain', 'rocket', 'cup', 'dahlia', 'record', 'cat', 'raccoon', 'moon']
export const INKS = { carmine: '#a5182f', prussian: '#16406b', green: '#1c5440', sepia: '#5d3a22', violet: '#4d2d70', black: '#24272e' }
export const inkOf = (post) => INKS[post.colour] ?? INKS.black

// The edge of a stamp: a rectangle with a small half circle cut out every 5 steps.
function perforated(width, height) {
  const side = (count, x, y) => Array(count).fill(`l${1.3 * x} ${1.3 * y}a1.200 1.200 0 0 0 ${2.4 * x} ${2.4 * y}l${1.3 * x} ${1.3 * y}`).join('')
  return `M0 0${side(width / 5, 1, 0)}${side(height / 5, 0, 1)}${side(width / 5, -1, 0)}${side(height / 5, 0, -1)}z`
}
const EDGE = perforated(100, 125)
let count = 0

// A post's stamp. Its price is how many minutes the post takes to read.
export function stamp(post) {
  const id = `engraving${++count}`
  const ink = inkOf(post)
  const picture = PICTURES.includes(post.picture) ? post.picture : 'moon'
  return drawing(`
    <svg class="stamp" viewBox="-1 -1 103 129" aria-hidden="true">
      <path d="${EDGE}" transform="translate(.4 .9)" fill="#000" opacity=".22"/>
      <path d="${EDGE}" fill="#fbf8ef" stroke="#bdb8a8" stroke-width=".35"/>
      <mask id="${id}"><image href="images/stamps/${picture}.webp" x="7" y="7" width="86" height="98" preserveAspectRatio="xMidYMid slice"/></mask>
      <path d="M7 7h86v98H7z" fill="${ink}" mask="url(#${id})"/>
      <path d="M6.500 6.500h87v99h-87z" fill="none" stroke="${ink}" stroke-width=".7"/>
      <g fill="${ink}" font-family="Libre Franklin, sans-serif" font-weight="800">
        <text x="6.300" y="116" font-size="9" textLength="40">POSTLY</text>
        <text x="93.500" y="116" font-size="9" text-anchor="end">${minutesToRead(post.body ?? '')} min</text>
      </g>
    </svg>`)
}

// The round mark with the date the post was sent, and the lines that cancel the stamp.
export function postmark(time) {
  const id = `mark${++count}`
  const date = dateOf(time)
  const day = date.toLocaleDateString('en-GB', { day: 'numeric', month: 'short' }).toUpperCase()
  const waves = [0, 1, 2, 3, 4, 5].map((i) => `M104 ${28 + i * 9}q14-7 28 0t28 0 28 0 28 0`).join('')
  return drawing(`
    <svg class="postmark" viewBox="0 0 220 104" aria-hidden="true">
      <filter id="${id}-worn" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency=".5" numOctaves="2" seed="${count % 9}"/><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -7 4.800"/><feComposite in="SourceGraphic" operator="in"/></filter>
      <g filter="url(#${id}-worn)" fill="none" stroke="#17191e" stroke-width="2.200">
        <circle cx="52" cy="52" r="48"/><circle cx="52" cy="52" r="30" stroke-width="1.400"/><path d="${waves}"/>
        <path id="${id}-top" d="M16.500 52a35.500 35.500 0 0 1 71 0" stroke="none"/><path id="${id}-low" d="M8.500 52a43.500 43.500 0 0 0 87 0" stroke="none"/>
        <g fill="#17191e" stroke="none" text-anchor="middle" font-family="Libre Franklin, sans-serif" font-weight="700" font-size="11.500">
          <text letter-spacing="1.500"><textPath href="#${id}-top" startOffset="50%">POSTLY</textPath></text><text letter-spacing="1.500"><textPath href="#${id}-low" startOffset="50%">SENT</textPath></text>
          <text x="52" y="50" font-size="14" font-weight="800">${day}</text><text x="52" y="64" font-size="12">${date.getFullYear()}</text>
        </g>
      </g>
    </svg>`)
}

// The front of an envelope: the writer's name, the stamp, and whatever is written on it.
export function envelope(post, ...children) {
  return make('span', { class: 'envelope' },
    make('span', { class: 'from' }, 'From ', make('b', {}, post.author.username), make('br'), post.topic),
    make('span', { class: 'postage' }, stamp(post), post.created_at && postmark(post.created_at)),
    make('span', { class: 'address' }, children))
}
