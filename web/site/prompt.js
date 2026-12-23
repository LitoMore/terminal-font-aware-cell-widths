import { hitTest, tintSpan, frameSpan } from './scenes.js'

const cell = 22,
  size = 36,
  height = 44
const el = (id) => document.getElementById(id)
const span = (n) => n + (n === 1 ? ' cell' : ' cells')
const styles = ['lean', 'classic', 'rainbow']

export function promptMetrics(wasm, glyph, fixed) {
  const ink = (glyph.ink * size) / glyph.em
  const auto = wasm.columns(ink, cell, 0)
  return { ink, auto, fixed: wasm.columns(ink, cell, fixed) }
}

// Start with the two halves of the native prompt. Measure each character in
// the browser before positioning the right half and drawing the connecting rule.
export function promptLayout(sample, icons, columns) {
  function runs(parts) {
    return parts.flatMap(([text, fg, bg, bold]) =>
      [...text].map((ch) => {
        const icon = icons.get(ch)
        return { ch, fg, bg, bold, icon, cols: icon?.fixed ?? 1 }
      }),
    )
  }
  function place(parts, x) {
    for (const part of parts) {
      part.start = x
      x += part.cols
    }
    return parts
  }
  const length = (parts) => parts.reduce((total, part) => total + part.cols, 0)
  const left = runs(sample.left)
  const right = runs(sample.right)
  const space = columns - length(left) - length(right)
  // Keep at least one cell at each edge and one between the two halves.
  const wrap = right.length > 0 && space < 3
  const margin = wrap ? 1 : Math.min(sample.margin, Math.floor((space - 1) / 2))
  const rows = [place(left, margin)]
  if (wrap) rows.push([])
  else if (sample.fill !== ' ') {
    const gap = sample.fill.repeat(space - 2 * margin)
    rows[0].push(...place(runs([[gap, '777777']]), margin + length(left)))
  }
  rows.at(-1).push(...place(right, columns - margin - length(right)))
  const [head, tail] = sample.cursor.map(runs)
  rows.push([
    ...place(head, margin),
    ...place(tail, columns - margin - length(tail)),
  ])
  return rows
}

function drawRows(canvas, rows, columns, paint, selected, hover) {
  // Use the same grid for text, the Powerline separators and pointer hits.
  canvas.width = columns * cell * 2
  canvas.height = rows.length * height * 2
  const c = canvas.getContext('2d')
  c.scale(2, 2)
  c.textBaseline = 'middle'
  c.textAlign = 'center'
  const frames = []
  for (const [line, parts] of rows.entries()) {
    c.save()
    c.translate(0, line * height)
    for (const { start, cols, icon, ch, fg, bg, bold } of parts) {
      const x = start * cell
      const width = cols * cell
      if (bg) {
        c.fillStyle = '#' + bg
        c.fillRect(x, 0, width, height)
      }
      const color = '#' + fg
      c.fillStyle = color
      if (icon) {
        const active = selected === icon.name
        if (active || icon === hover) {
          tintSpan(c, x, 0, width, height, active)
          frames.push({ x, y: line * height, width, active })
        }
        paint(c, icon.glyph, x, (height - size) / 2, width, size, color, true)
      } else if (ch === '\ue0ba' || ch === '\ue0bc') {
        // Slanted segments are grid geometry and need no Powerline font.
        c.beginPath()
        c.moveTo(x + cell, 0)
        c.lineTo(x, height)
        c.lineTo(ch === '\ue0ba' ? x + cell : x, ch === '\ue0ba' ? height : 0)
        c.fill()
      } else if (ch === '─') {
        c.fillRect(x, height / 2 - 1, cell, 2)
      } else {
        c.font = (bold ? 'bold ' : '') + size + 'px Menlo, Consolas, monospace'
        c.fillText(ch, x + cell / 2, height / 2)
      }
    }
    c.restore()
  }
  // The gallery fits 84 columns into about 70% of the desktop prompt width.
  // Keeping that ratio on phones gives a visible, roughly one-pixel stroke.
  const frameScale = 0.7
  for (const { x, y, width, active } of frames) {
    // Keep the stroke off the ink even when a fixed width fills every cell.
    const pad = 1 + 2 * frameScale
    frameSpan(c, x - pad, y, width + 2 * pad, height, active, frameScale)
  }
}

function powerlevel10k({ data, get, paint, wasm, pressed, button, copy }) {
  const narrow = window.matchMedia('(max-width: 760px)')
  let project = 'src',
    fixed = 0,
    selected = 'Folder'
  const controls = new Map()
  const names = [
    'Ubuntu',
    'Folder',
    'GitHub',
    'Branch',
    'Hourglass',
    'Go',
    'Clock',
  ]
  const icons = new Map()
  for (const name of names) {
    const glyph = get(name)
    icons.set(glyph.text, { name, glyph, ...promptMetrics(wasm, glyph, 0) })
    const b = button('prompt-icons', name, () => {
      selected = name
      draw()
    })
    const tile = document.createElement('canvas')
    tile.width = 144
    tile.height = 72
    paint(tile.getContext('2d'), glyph, 0, 4, 144, 64, '#c4ece9', true)
    const count = document.createElement('span')
    b.prepend(tile)
    b.append(count)
    controls.set(name, { b, count })
  }
  function draw() {
    const columns = narrow.matches ? 46 : 84
    const samples = data.prompts[project]
    const shown = new Set()
    for (const icon of icons.values()) icon.fixed = fixed || icon.auto
    for (const [i, style] of styles.entries()) {
      const canvas = el(style)
      const rows = promptLayout(samples[i], icons, columns)
      drawRows(canvas, rows, columns, paint, selected)
      const label = rows
        .map((row) =>
          row
            .map(({ icon, ch }) => {
              if (icon) {
                shown.add(icon.name)
                return icon.name + ' (' + span(icon.fixed) + ')'
              }
              return ch.replace(/[\ue0ba\ue0bc─╭╮╰╯╱░▒▓·]/g, ' ')
            })
            .join(''),
        )
        .join(' ')
        .replace(/ +/g, ' ')
        .trim()
      canvas.setAttribute('aria-label', style + ' prompt, ' + label)
      function target(event) {
        const box = canvas.getBoundingClientRect()
        const x = (event.clientX - box.left) / box.width
        const y = (event.clientY - box.top) / box.height
        return hitTest(rows[Math.floor(y * rows.length)], x * columns)?.icon
      }
      let hover
      function preview(icon) {
        canvas.style.cursor = icon ? 'pointer' : 'default'
        if (icon === hover) return
        hover = icon
        drawRows(canvas, rows, columns, paint, selected, hover)
      }
      canvas.onpointermove = (event) => {
        if (event.pointerType !== 'touch') preview(target(event))
      }
      canvas.onpointerleave = () => preview()
      canvas.onclick = (event) => {
        const icon = target(event)
        if (icon) {
          selected = icon.name
          draw()
        }
      }
    }
    for (const { name, glyph, ink, auto, fixed: cols } of icons.values()) {
      const { b, count } = controls.get(name)
      b.hidden = !shown.has(name)
      pressed(b, selected === name)
      count.textContent = cols
      b.setAttribute('aria-label', name + ', ' + span(cols))
      if (name === selected) {
        el('icon-info').textContent = [
          name,
          glyph.code,
          ink.toFixed(2) + ' px',
          span(auto) + ' measured',
          ...(fixed ? [span(cols) + ' fixed'] : []),
        ].join('  ·  ')
        el('copy-icon-text').onclick = () => copy(glyph.text)
      }
    }
    pressed(el('src'), project === 'src')
    pressed(el('api'), project === 'api')
    widths.forEach((b, n) => pressed(b, n === fixed))
  }
  const widths = [0, 1, 2, 3].map((n) =>
    button('icon-widths', n ? span(n) : 'Auto', () => {
      fixed = n
      draw()
    }),
  )
  for (const id of ['src', 'api']) {
    el(id).onclick = () => {
      project = id
      selected = id === 'src' ? 'Folder' : 'Go'
      draw()
    }
  }
  narrow.addEventListener('change', draw)
  draw()
}

function starship({ wasm, get, paint, button, pressed, copy }) {
  const go = get('Go')
  let fixed = 2
  function line(id, cols) {
    const canvas = el(id)
    const icons = new Map([[go.text, { name: 'Go', glyph: go, fixed: cols }]])
    const sample = {
      left: [
        ['~/api', '87c4ff'],
        [' on ', 'e0e9ed'],
        ['main', 'c1aeff'],
        [' via ', 'e0e9ed'],
        [go.text + ' v1.26.0', '64e8e1'],
        [' ❯', '85e3bd'],
        [' go test', 'e0e9ed'],
        [' ', '85e3bd', '85e3bd'],
      ],
      right: [],
      cursor: [[], []],
      fill: ' ',
      margin: 0,
    }
    const [row] = promptLayout(sample, icons, 42)
    drawRows(canvas, [row], 42, paint)
    canvas.setAttribute(
      'aria-label',
      '~/api on main, Go symbol spanning ' +
        span(cols) +
        ', version 1.26.0, go test',
    )
  }
  function draw() {
    const { ink, auto, fixed: cols } = promptMetrics(wasm, go, fixed)
    line('fixed-line', cols)
    line('auto-line', auto)
    el('fixed-span').textContent = span(cols)
    el('auto-span').textContent = span(auto)
    el('go-shift').textContent = span(auto - cols) + ' right'
    el('go-code').textContent = go.code
    el('go-ink').textContent = ink.toFixed(2) + ' px'
    const grid = el('go-grid')
    grid.width = auto * cell * 6
    const c = grid.getContext('2d')
    c.scale(6, 6)
    c.strokeStyle = '#315060'
    c.lineWidth = 0.5
    for (let i = 0; i < auto; i++) c.strokeRect(i * cell, 0, cell, height)
    paint(c, go, 0, (height - size) / 2, auto * cell, size, '#64e8e1', true)
    widths.forEach((b, i) => pressed(b, i + 1 === fixed))
  }
  const widths = [1, 2, 3].map((n) =>
    button('prompt-widths', span(n), () => {
      fixed = n
      draw()
    }),
  )
  el('copy-go').onclick = () => copy(go.text)
  draw()
}

export function promptDemo(options) {
  const intro = el('prompt-intro').textContent
  powerlevel10k(options)
  starship(options)
  function show(p10k) {
    options.pressed(el('p10k'), p10k)
    options.pressed(el('starship'), !p10k)
    el('p10k-view').hidden = !p10k
    el('starship-view').hidden = p10k
    el('prompt-intro').textContent = p10k
      ? intro
      : 'Watch the Go logo and the version that follows it as the width changes.'
  }
  el('p10k').onclick = () => show(true)
  el('starship').onclick = () => show(false)
  show(true)
}
