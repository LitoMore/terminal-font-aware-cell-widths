import { ratatuiDemo } from './ratatui.js'
import { promptDemo } from './prompt.js'
import { queryDemo } from './query.js'
import { describe } from './scenes.js'
import { gallery } from './gallery.js'
import { load } from './font.js'
import noticesURL from './generated/notices.txt?url'

const $ = (id) => document.getElementById(id)
const text = (id, t) => ($(id).textContent = t)
const pressed = (el, on) => el.setAttribute('aria-pressed', String(on))
const cyan = '#65efdb',
  ice = '#d1e1f1',
  dim = '#859db7',
  hot = '#ff897e'
const mono = 'Menlo, Consolas, monospace'
function label(ctx, t, x, y, size, color = dim, align = 'center') {
  ctx.fillStyle = color
  ctx.font = '500 ' + size + 'px ' + mono
  ctx.textAlign = align
  ctx.textBaseline = 'middle'
  ctx.fillText(t, x, y)
}
function context(canvas) {
  const c = canvas.getContext('2d')
  c.clearRect(0, 0, canvas.width, canvas.height)
  return c
}
function rect(c, x, y, w, h, stroke, fill, line = 1.5) {
  if (fill) {
    c.fillStyle = fill
    c.fillRect(x, y, w, h)
  }
  c.strokeStyle = stroke
  c.lineWidth = line
  c.strokeRect(x, y, w, h)
}
function button(parent, title, click) {
  const b = document.createElement('button')
  b.textContent = title
  b.onclick = click
  $(parent).append(b)
  return b
}
function tile(b, w, h) {
  const canvas = document.createElement('canvas')
  canvas.width = w
  canvas.height = h
  b.prepend(canvas)
  return context(canvas)
}
let timer
async function copy(value) {
  try {
    if (!navigator.clipboard) throw new Error('Clipboard unavailable')
    await navigator.clipboard.writeText(value)
    text(
      'toast',
      value.length === 1
        ? 'Character copied'
        : value.length + ' characters copied',
    )
    $('toast').hidden = false
    clearTimeout(timer)
    timer = setTimeout(() => ($('toast').hidden = true), 1800)
  } catch {
    window.prompt('Copy the selected Unicode text', value)
  }
}
function init({ data, wasm, get, paint, row }) {
  const states = ['Online', 'Damaged', 'Offline']
  const phase = () => wasm.state(8)
  let page = 'ratatui',
    playing = false,
    preview = 0,
    selectedRow = 8,
    selectedCol = 8,
    selected,
    geometry = []
  let lab = 'AMD',
    style = 'Candy',
    borderText = ''
  let loop = 0,
    held = 0,
    lastMove = 0
  const px = 20,
    left = 80,
    top = 40
  function drawMap() {
    const c = context($('boss'))
    geometry = data.rows[0][preview].map(row)
    const active = geometry[selectedRow].find(
      (p) => selectedCol >= p.start && selectedCol < p.start + p.cols,
    )
    selected = active
    for (const [i, parts] of geometry.entries()) {
      const y = top + i * px * 2
      label(
        c,
        String(i + 1).padStart(2, '0'),
        40,
        y + px,
        18,
        i === selectedRow ? cyan : dim,
      )
      label(
        c,
        '×' + parts.length,
        1400,
        y + px,
        17,
        i === selectedRow ? cyan : dim,
      )
      for (const part of parts) {
        const x = left + part.start * px,
          w = part.cols * px
        const engine = part.name.startsWith('engine')
        rect(
          c,
          x,
          y,
          w,
          px * 2,
          engine ? '#32877f' : '#394c60',
          part === active ? '#146560' : engine ? '#0e3439' : null,
        )
        paint(
          c,
          part.name,
          x,
          y,
          w,
          px * 2,
          part === active ? '#ffffff' : engine ? cyan : ice,
        )
      }
    }
    rect(
      c,
      left + active.start * px,
      top + selectedRow * 40,
      active.cols * px,
      40,
      cyan,
      null,
      3,
    )
    inspect(
      $('boss'),
      selectedRow,
      geometry[selectedRow],
      active,
      (part) => {
        selectedCol = part.start
        drawMap()
      },
      (delta) => {
        selectedRow = (selectedRow + delta + 12) % 12
        drawMap()
      },
    )
    Array.from($('engines').children).forEach((b, i) =>
      pressed(b, i === preview),
    )
  }

  function inspect(canvas, line, parts, active, choose, step) {
    const g = active.glyph || (active.name ? get(active.name) : active)
    const n = active.cols
    const tag = 'Row ' + String(line + 1).padStart(2, '0')
    text('part', describe(active))
    text('rowtag', tag)
    text('cp', g.code)
    text('span', n + (n === 1 ? ' column' : ' columns'))
    text(
      'position',
      n === 1 ? active.start + 1 : active.start + 1 + '–' + (active.start + n),
    )
    text('rowlabel', tag)
    text(
      'rowcount',
      parts.length +
        (canvas === $('scene')
          ? ' visible'
          : parts.length === 1
            ? ' character'
            : ' characters'),
    )
    const s = context($('strip')),
      w = Math.min(n * 69, 644),
      x = (720 - w) / 2
    if (active.name) paint(s, g, x, 17, w, 118, ice, true)
    else label(s, g.text, 360, 76, 100, ice)
    s.strokeStyle = '#5bb6b1'
    s.lineWidth = 2
    s.beginPath()
    s.moveTo(x, 149)
    s.lineTo(x, 169)
    s.moveTo(x, 159)
    s.lineTo(x + w, 159)
    s.moveTo(x + w, 149)
    s.lineTo(x + w, 169)
    s.stroke()
    label(s, n + (n === 1 ? ' cell' : ' cells'), 360, 185, 23, cyan)
    const seq = $('breaks')
    const focused = seq.contains(document.activeElement)
    seq.replaceChildren()
    let current
    for (const part of parts) {
      const b = button('breaks', part.cols, () => choose(part))
      b.style.flex = part.cols
      b.title =
        (part.code || get(part.name).code) + ' · Column ' + (part.start + 1)
      b.setAttribute('aria-label', b.title)
      pressed(b, part === active)
      if (part === active) current = b
    }
    if (focused) current.focus({ preventScroll: true })
    seq.scrollLeft =
      current.offsetLeft - (seq.clientWidth - current.offsetWidth) / 2
    canvas.setAttribute(
      'aria-label',
      tag +
        ', ' +
        g.code +
        ', ' +
        $('span').textContent +
        '. Use arrow keys to inspect other characters.',
    )
    $('up').onclick = () => step(-1)
    $('down').onclick = () => step(1)
    $('copyglyph').onclick = () => copy(g.text)
  }
  function engine(i) {
    preview = i
    if (selectedRow < 5 || selectedRow > 10) selectedRow = 8
    selectedCol = 8
    drawMap()
  }
  states.forEach((state, i) => {
    const b = button('engines', state, () => engine(i))
    const c = tile(b, 200, 240)
    for (let j = 0; j < 6; j++)
      paint(c, 'engine' + i + 'r' + (j + 5), 0, j * 40, 200, 40, ice)
  })
  $('boss').onclick = (e) => {
    const r = $('boss').getBoundingClientRect()
    const col = Math.floor(
      (((e.clientX - r.left) / r.width) * 1440 - left) / px,
    )
    const line = Math.floor((((e.clientY - r.top) / r.height) * 560 - top) / 40)
    if (col >= 0 && col < 64 && line >= 0 && line < 12) {
      selectedCol = col
      selectedRow = line
      drawMap()
    }
  }
  function drawGame() {
    const c = context($('game')),
      v = wasm.state
    const [
      player,
      boss,
      damage,
      hp,
      lives,
      flash,
      block,
      hit,
      status,
      dragon,
      shots,
      drops,
    ] = Array.from({ length: 12 }, (_, i) => v(i))
    const unit = 18
    function glyph(name, x, y, color) {
      paint(c, name, x * unit, y * 36, get(name).cols * unit, 36, color)
    }
    for (let i = 0; i < 125; i++) {
      c.fillStyle = i % 4 === 0 ? '#53647b' : '#324558'
      const x = (i * 937) % 1512,
        y = 80 + ((i * 619) % 700)
      c.fillRect(x, y, (i % 3) + 1, (i % 3) + 1)
      if (i % 9 === 0) {
        c.fillRect(x - 4, y, 10, 2)
        c.fillRect(x, y - 4, 2, 10)
      }
    }
    const engineStatus = states[damage].toUpperCase()
    text('caption', dragon ? 'BONE WYRM' : 'ENGINE  /  ' + engineStatus)
    $('caption').style.color = dragon ? ice : [cyan, '#ffcc78', hot][damage]
    glyph('STARFALL', 2, 0.65, cyan)
    label(
      c,
      block
        ? 'ARMOR DEFLECTED'
        : flash
          ? 'CORE HIT'
          : dragon
            ? 'AIM FOR THE SKULL'
            : 'AIM FOR THE CORE',
      735,
      43,
      25,
      block ? hot : ice,
    )
    for (let i = 0; i < 8; i++)
      glyph(i < hp ? 'step' : 'empty', 58 + i, 0.65, hot)
    for (let i = 0; i < 3; i++)
      glyph('heart', 73 + i * 3, 0.65, i < lives ? hot : '#39465e')
    const layout = data.rows[flash ? 1 : 0][damage]
    for (let i = 0; i < 12; i++) {
      for (const { name, start } of row(dragon ? ['dragon' + i] : layout[i])) {
        const shade = dragon
          ? flash
            ? 'white'
            : '#decdff'
          : name.startsWith('engine')
            ? [ice, '#ffcc78', dim][damage]
            : name.startsWith('flash')
              ? 'white'
              : ice
        glyph(name, boss - 32 + start, 2 + i, shade)
      }
    }
    for (let i = 0; i < shots + drops; i++) {
      const x = v(12 + 2 * i),
        y = v(13 + 2 * i) - 2
      if (i < shots) glyph('bolt', x, y, cyan)
      else glyph('missile', x - 1, y, hot)
    }
    if (status === 0) glyph('aim', boss + (dragon ? -4 : 4), 14, cyan)
    for (let i = 0; i < 4; i++)
      glyph(
        (hit ? 'falconHit' : 'falcon') + i,
        player - 6,
        18 + i,
        hit ? hot : ice,
      )
    if (status !== 1) {
      const t = [
        'PRESS SPACE OR FIRE',
        '',
        'PAUSED',
        'SECTOR CLEAR',
        'SHIP LOST',
      ][status]
      rect(c, 530, 561, 452, 57, cyan, '#123536', 2)
      label(c, t, 756, 590, 28, cyan)
    }
    text('fire', status > 2 ? 'Replay' : 'Fire')
    text('pause', status === 2 ? 'Resume' : 'Pause')
    $('pause').disabled = ![1, 2].includes(status)
    $('fire').disabled = status === 2
    text('objective', dragon ? 'Bone Wyrm' : 'Sun Eater')
    text(
      'mission',
      dragon
        ? 'Hit the center of the skull eight times. Use the arrows to dodge incoming fire.'
        : 'Hit the left engine twice to stop the ship. Land eight shots on the diamond core to win.',
    )
    text('swap', dragon ? 'Switch to Sun Eater' : 'Switch to Bone Wyrm')
  }
  function input(key) {
    wasm.input(key)
    drawGame()
  }
  function pause() {
    held = 0
    if (phase() === 1) input(3)
  }
  function mode(play) {
    if (!play) pause()
    playing = play
    $('mapview').hidden = $('inspector').hidden = play
    $('playview').hidden = $('instructions').hidden = !play
    pressed($('inspect'), !play)
    pressed($('play'), play)
    text(
      'hint',
      play
        ? 'Use the on-screen controls or the keyboard. Press G to inspect the ship.'
        : 'Select a box to inspect one character. Change the engine state to replace six glyphs without moving the hull.',
    )
    if (play) drawGame()
    else {
      text('caption', '64 COL × 12 ROW')
      $('caption').style.color = ''
      preview = wasm.state(2)
      drawMap()
    }
  }
  $('inspect').onclick = () => {
    if (page === 'fleet') location.hash = 'starfall'
    else mode(false)
  }
  $('play').onclick = () => {
    if (page === 'fleet') {
      location.hash = 'play'
      return
    }
    mode(true)
    $('game').focus({ preventScroll: true })
  }
  $('swap').onclick = () => {
    input(5)
    $('game').focus({ preventScroll: true })
  }
  document.querySelectorAll('[data-key]').forEach((b) => {
    const k = Number(b.dataset.key)
    b.onpointerdown = (e) => {
      if (b.disabled || k > 2 || e.button !== 0) return
      b.setPointerCapture(e.pointerId)
      held = k
      lastMove = performance.now()
      input(k)
    }
    b.onlostpointercapture =
      b.onpointercancel =
      b.onpointerup =
        () => (held = 0)
    b.onclick = (e) => {
      if (k > 2 || !e.detail) input(k)
      $('game').focus({ preventScroll: true })
    }
  })
  loop = setInterval(() => {
    if (!playing || page !== 'starfall' || $('guide').open || $('credits').open)
      return
    if (held && performance.now() - lastMove >= 150) wasm.input(held)
    if (phase() === 1) {
      wasm.tick()
      drawGame()
    } else if (held) drawGame()
  }, 105)
  window.addEventListener('pagehide', (e) => {
    pause()
    if (!e.persisted) clearInterval(loop)
  })
  window.addEventListener('blur', pause)
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) pause()
  })
  function measure() {
    const g = get(lab),
      size = +$('size').value,
      cell = +$('cell').value,
      explicit = +$('override').value
    const ink = (g.ink * size) / g.em,
      cols = wasm.columns(ink, cell, explicit),
      pad = wasm.inset(ink, cell, cols)
    // Fixed magnification. Extend the scrollable surface for long samples.
    const zoom = 3,
      w = cell * zoom,
      high = size * zoom
    const canvas = $('measure')
    canvas.width = Math.max(1440, (cols + 2) * w + 120)
    canvas.style.width = (canvas.width / 1440) * 100 + '%'
    const c = context(canvas),
      middle = canvas.width / 2
    const x = middle - (cols * w) / 2
    const actualW = Math.min(ink * zoom, cols * w)
    const y = (610 - high) / 2
    rect(c, x, y, cols * w, high, '#5bcabf', '#103034', 2)
    for (let i = -1; i <= cols; i++) {
      rect(c, x + i * w, y, w, high, '#476376', null, 1.5)
      if (i >= 0 && i < cols && (cols <= 24 || i % 5 === 0))
        label(
          c,
          i + 1,
          x + (i + 0.5) * w,
          y + high + 35,
          Math.min(w * 0.7, 24),
          dim,
        )
    }
    label(c, 'A', x - w / 2, 305, Math.min(w * 1.5, high), ice)
    label(c, 'B', x + (cols + 0.5) * w, 305, Math.min(w * 1.5, high), ice)
    paint(c, lab, middle - actualW / 2, y, actualW, high, cyan, true)
    c.fillStyle = '#ffe099'
    c.fillRect(x + cols * w - 2, y - 9, 4, high + 18)
    label(c, cols + ' COLUMNS', middle, y - 56, 25, cyan)
    text('fontname', lab === 'Laurel' ? 'ORNAMENT MONO' : 'SIMPLE ICONS FIT')
    text('labcode', g.code)
    text('cellout', cell + ' px')
    text('sizeout', size + ' px')
    text('raw', ink.toFixed(2) + ' px')
    text('assigned', cols + ' columns')
    text('pad', pad.toFixed(2) + ' px')
    text(
      'formula',
      explicit
        ? 'Explicit width wins. The outline scales down if it exceeds the allocated space.'
        : ink.toFixed(2) +
            ' px ÷ ' +
            cell +
            ' px = ' +
            (ink / cell).toFixed(2) +
            ' cells. Rounded up to ' +
            cols +
            ' columns' +
            (ink / cell > 64 ? ' at the 64-column limit.' : '.') +
            ' The yellow line marks the cursor position.',
    )
    ;[...$('icons').children].forEach((b) => pressed(b, b.title === lab))
  }
  for (const name of ['Go', 'AMD', 'AMG', 'Laurel']) {
    const b = button('icons', '', () => {
      lab = name
      measure()
    })
    b.title = name
    b.setAttribute('aria-label', name)
    paint(tile(b, 300, 105), name, 6, 18, 288, 69, ice, true)
  }
  for (const id of ['cell', 'size', 'override']) $(id).oninput = measure
  $('resetlab').onclick = () => {
    lab = 'AMD'
    $('size').value = 36
    $('cell').value = 22
    $('override').value = 0
    measure()
  }

  const styles = Object.keys(data.borders)
  function borders() {
    const n = +$('length').value,
      pieces = row(data.borders[style][n - 4]),
      total = pieces.reduce((a, b) => a + b.cols, 0)
    // Match the native 84-column terminal, including whole-cell centering.
    const c = context($('border'))
    const cell = c.canvas.width / 84,
      line = cell * 2
    const start = Math.floor((84 - total) / 2)
    const [stem, accent] =
      style === 'Candy'
        ? ['candy', '#ffacce']
        : style === 'Circuit'
          ? ['circuit', cyan]
          : ['rose', '#ffd388']
    for (let i = 0; i < 5; i++)
      paint(c, stem + i, 10 * cell, (2 + i) * line, 64 * cell, line, accent)
    label(
      c,
      total +
        ' COLUMNS    /    ' +
        pieces.length +
        ' ' +
        (pieces.length === 1 ? 'CHARACTER' : 'CHARACTERS'),
      c.canvas.width / 2,
      10 * line,
      25,
      ice,
    )
    for (const [i, part] of pieces.entries()) {
      const x = (start + part.start) * cell,
        w = part.cols * cell
      const color = [accent, ice, '#bfa4ff'][i % 3]
      rect(c, x, 12 * line, w, line, '#637283', '#182937', 2)
      paint(c, part.name, x, 12 * line, w, line, color)
      label(c, part.cols, x + w / 2, 14 * line, Math.min(25, w * 0.85), color)
      if (w > 140) label(c, get(part.name).code, x + w / 2, 15 * line, 22, dim)
    }
    borderText = pieces.map((p) => get(p.name).text).join('')
    text('total', total + ' columns')
    text('count', pieces.length)
    text('lengthout', n)
    text(
      'sum',
      pieces.length === 1
        ? get(pieces[0].name).code
        : pieces.map((p) => p.cols).join(' + ') + ' = ' + total,
    )
    ;[...$('styles').children].forEach((b) =>
      pressed(b, b.textContent === style),
    )
    ;[...$('presets').children].forEach((b) => pressed(b, +b.textContent === n))
  }
  for (const name of styles)
    button('styles', name, () => {
      style = name
      borders()
    })
  for (const n of [11, 23, 64, 65, 66])
    button('presets', n, () => {
      $('length').value = n
      borders()
    })
  $('length').oninput = borders
  $('copyborder').onclick = () => copy(borderText)

  const viewer = gallery({
    data,
    get,
    wasm,
    paint,
    inspect,
    button,
    pressed,
    rect,
  })
  function displayScene() {
    viewer.show(page, style, (next) => {
      style = next
      displayScene()
    })
  }
  function route() {
    pause()
    viewer.music.close()
    const hash = location.hash.slice(1)
    const aliases = {
      fleet: 'starfall',
      loom: 'borders',
      dividers: 'specimens',
      play: 'starfall',
    }
    const nav = [...document.querySelectorAll('nav a')]
    page =
      Object.hasOwn(aliases, hash) || nav.some((a) => a.hash.slice(1) === hash)
        ? hash
        : 'ratatui'
    for (const a of nav) {
      if ((aliases[page] || page) === a.hash.slice(1))
        a.setAttribute('aria-current', 'page')
      else a.removeAttribute('aria-current')
    }
    const section =
      page === 'play'
        ? 'starfall'
        : ['ratatui', 'prompt', 'starfall', 'width', 'borders', 'query'].includes(page)
          ? page
          : 'gallery'
    for (const el of document.querySelectorAll('#app > section'))
      el.hidden = section !== el.id
    // Reuse the same controls when a view moves to the shared gallery layout.
    for (const group of document.querySelectorAll('[data-modes]')) {
      group.hidden = group.dataset.modes !== (aliases[page] || page)
      if (group.hidden) continue
      $(section).querySelector('.intro').append(group)
      for (const link of group.querySelectorAll('a')) {
        if (link.hash === '#' + page) link.setAttribute('aria-current', 'page')
        else link.removeAttribute('aria-current')
      }
    }
    if (page === 'fleet') {
      pressed($('inspect'), false)
      pressed($('play'), false)
    }
    if (section === 'gallery') displayScene()
    else if (page === 'ratatui') {
      if (!$('tui-icons').childElementCount)
        ratatuiDemo({ wasm, get, paint, pressed, copy })
    } else if (page === 'prompt') {
      if (!$('prompt-widths').childElementCount)
        promptDemo({ data, wasm, get, paint, button, pressed, copy })
    } else if (page === 'query') {
      if (!$('query-rows').childElementCount)
        queryDemo({ data, wasm, get })
    } else if (page === 'width') measure()
    else if (page === 'borders') borders()
    else {
      $('ship-layout').append($('inspector'))
      const play = page === 'play'
      if (play) {
        page = 'starfall'
        history.replaceState(null, '', '#starfall')
      }
      mode(play)
      if (play) $('game').focus({ preventScroll: true })
    }
    window.scrollTo(0, 0)
  }
  window.addEventListener('hashchange', route)
  window.addEventListener('keydown', (e) => {
    if (
      e.altKey ||
      e.ctrlKey ||
      e.metaKey ||
      $('guide').open ||
      $('credits').open ||
      e.target.matches('select,input:not([type="checkbox"])')
    )
      return
    const k = e.key.toLowerCase()
    if (!$('gallery').hidden) {
      if (viewer.music.open) {
        if (k === ' ' && e.target.matches('button,a,input')) return
        if (k === ' ' || k.startsWith('arrow')) {
          e.preventDefault()
          if (!e.repeat || k === 'arrowleft' || k === 'arrowright')
            viewer.music.key(k)
        }
        return
      }
      if (k.startsWith('arrow')) {
        e.preventDefault()
        viewer.move(k)
      }
      return
    }
    if (page === 'borders') {
      if (k === 't') {
        style = styles[(styles.indexOf(style) + 1) % styles.length]
        borders()
      }
      if (['+', '=', '-', 'arrowleft', 'arrowright'].includes(k)) {
        e.preventDefault()
        $('length').value =
          +$('length').value + (['-', 'arrowleft'].includes(k) ? -1 : 1)
        borders()
      }
      return
    }
    if (page !== 'starfall') return
    if (k === 'g' && !e.repeat) {
      mode(!playing)
      $(playing ? 'game' : 'boss').focus({ preventScroll: true })
      return
    }
    if (!playing) {
      if (k === 'e') engine((preview + 1) % 3)
      if (k.startsWith('arrow')) {
        e.preventDefault()
        if (k === 'arrowup' || k === 'arrowdown')
          selectedRow = Math.max(
            0,
            Math.min(11, selectedRow + (k === 'arrowup' ? -1 : 1)),
          )
        else
          selectedCol = Math.max(
            0,
            Math.min(
              63,
              k === 'arrowleft'
                ? selected.start - 1
                : selected.start + selected.cols,
            ),
          )
        drawMap()
      }
      return
    }
    if (k === ' ' && e.target.matches('button,a')) return
    const key = {
      a: -1,
      d: 1,
      arrowleft: -1,
      arrowright: 1,
      ' ': 2,
      p: 3,
      r: 4,
      b: 5,
    }[k]
    if (key !== undefined) {
      e.preventDefault()
      if (!e.repeat || key < 3) input(key)
    }
  })
  $('help').onclick = () => {
    pause()
    $('guide').showModal()
  }
  $('licenses').onclick = async () => {
    pause()
    $('credits').showModal()
    document.querySelector('#credits pre').textContent = await fetch(
      noticesURL,
    ).then((r) => r.text())
  }
  $('close').onclick = () => $('guide').close()
  $('dismiss').onclick = () => $('credits').close()
  $('app').hidden = false
  route()
  $('loading').hidden = true
}
load()
  .then(init)
  .catch((e) => {
    text(
      'loading',
      'The demo could not start. Reload this page or try a browser with WebAssembly enabled. ' +
        e.message,
    )
    console.error(e)
  })
