// Copy the symbols before the next draw replaces the Rust buffer.
const decoder = new TextDecoder()
function read(wasm, ptr, len) {
  return decoder.decode(new Uint8Array(wasm.memory.buffer, ptr, len))
}

export function frame(wasm, index, mode, font = 0, size = 36, cell = 22) {
  const length = wasm.tui_frame(index, mode, font, size, cell)
  if (!length) throw new Error('Invalid Ratatui sample')
  return Array.from({ length }, (_, x) => ({
    symbol: read(wasm, wasm.tui_cell(x, 0), wasm.tui_cell(x, 1)),
    width: wasm.tui_cell(x, 2),
    changed: Boolean(wasm.tui_cell(x, 3)),
  }))
}

const AWARE = 0,
  PROVIDED = 1,
  FIXED = 2,
  TEXT = 3

export function ratatuiDemo({ wasm, get, paint, pressed, copy }) {
  const el = (id) => document.getElementById('tui-' + id)
  const text = (id, value) => (el(id).textContent = value)
  const modes = [...el('modes').children]
  const samples = Array.from({ length: wasm.tui_count() }, (_, i) => {
    const field = (n) => wasm.tui_sample(i, n)
    const name = read(wasm, field(3), field(4))
    const button = document.createElement('button')
    const tile = document.createElement('canvas')
    tile.width = 360
    tile.height = 180
    button.append(tile, name)
    button.onclick = () => draw(i, mode)
    el('icons').append(button)
    return {
      name,
      button,
      tile,
      cp: field(0),
      advance: field(1),
      step: field(2),
    }
  })
  let index = samples.findIndex((s) => s.name === 'AMG')
  let mode = AWARE
  let measuredFont = 0
  let tileFont
  // Keep the font's aspect ratio and the chosen pixel scale, including
  // fractional space left over after rounding the glyph up to whole cells.
  function icon(g, width, height, size) {
    const canvas = document.createElement('canvas')
    canvas.width = width * 4
    canvas.height = height * 4
    const ctx = canvas.getContext('2d')
    ctx.scale(4, 4)
    const ink = (g.ink * size) / g.em
    const box = Math.min(width, ink)
    paint(ctx, g, (width - box) / 2, 0, box, height, '#65efdb', true)
    return canvas
  }

  function draw(next, output) {
    index = next
    mode = output
    const aware = mode === AWARE
    const plain = mode === TEXT
    const font = aware ? measuredFont : 1
    const variant = font ? 'code7' : 'fit'
    const size = +el('size').value
    const cell = +el('cell').value
    const { cp, name, advance, step } = samples[index]
    const row = frame(wasm, index, mode, font, size, cell)
    const b = row.findLastIndex((c) => c.symbol === 'B')
    const span = b - 1
    const grid = el('grid')
    // Keep the previous suffix in view when a space erases it.
    const count = Math.min(
      row.length,
      Math.max(20, b + 2, row.findLastIndex((c) => c.changed) + 1),
    )
    const height = Math.max(cell * 2, Math.ceil(size * 1.2))
    grid.style.setProperty('--count', count)
    grid.style.aspectRatio = count * cell + ' / ' + height
    grid.style.minWidth = count * 10 + 'px'
    grid.classList.toggle('dense', count > 30)
    grid.replaceChildren()
    const writes = []
    row.slice(0, count).forEach(({ symbol, width, changed }, x) => {
      const slot = document.createElement('div')
      slot.dataset.column = x + 1
      if (x > 0 && x < b) slot.classList.add('mark')
      if (x === b) slot.classList.add('after')
      if (changed) {
        slot.classList.add('written')
        writes.push(x + 1)
      }
      if (!plain && x === 1) {
        const glyph = get(symbol.codePointAt(0), variant)
        const logo = icon(glyph, width * cell, height, size)
        logo.style.width = width * 100 + '%'
        slot.append(logo)
      } else slot.textContent = symbol
      grid.append(slot)
    })
    const summary =
      span + (span === 1 ? ' cell' : ' cells') + ' · B in column ' + (b + 1)
    grid.setAttribute(
      'aria-label',
      'A, ' + name + (plain ? ' text, ' : ' icon, ') + summary,
    )
    text('range', 'COLS 1–' + count)
    text('summary', summary)
    text(
      'updates',
      writes.length ? 'Writes at ' + writes.join(', ') : 'No cell writes',
    )
    text('name', name)
    text('code', plain ? 'ASCII' : get(cp, variant).code)
    text('sizeout', size + ' px')
    text('cellout', cell + ' px')
    el('font').value = font
    el('font').disabled = !aware
    el('size').disabled = el('cell').disabled = plain

    if (aware) {
      const g = get(cp, variant)
      const ink = (g.ink * size) / g.em
      text('output', 'MEASURED INK')
      text('formula', '⌈' + ink.toFixed(2) + ' ÷ ' + cell + '⌉ = ' + span)
      text(
        'detail',
        'Rust rounds the ink width up to whole cells. Canvas draws one Unicode character.',
      )
    } else if (mode === PROVIDED) {
      text('output', 'CODE 7 ADVANCE')
      text('formula', advance + ' ÷ ' + step + ' = ' + span)
      text(
        'detail',
        'Each half em suggests one cell. The column count stays fixed as you resize the glyph.',
      )
    } else if (mode === FIXED) {
      text('output', 'FIXED WIDTH')
      text('formula', '2 cells')
      text(
        'detail',
        'The icon scales down to fit two cells. The character stays the same.',
      )
    } else {
      text('output', 'ASCII LABEL')
      text('formula', name + ' → ' + span + ' cells')
      text(
        'detail',
        'Each letter occupies one cell. This fallback works without an icon font.',
      )
    }
    text('copy-label', plain ? 'Copy text' : 'Copy character')
    el('copy').onclick = () => copy(plain ? name : row[1].symbol)
    // Export a stock-terminal example separately from the Canvas rendering path.
    el('command').hidden = aware
    el('command').onclick = () => {
      const value = plain
        ? name
        : '\\033]66;w=' + span + ';\\u' + cp.toString(16).toUpperCase() + '\\a'
      copy("printf 'A" + value + "B\\n'")
    }
    samples.forEach(({ button, tile, cp }, i) => {
      pressed(button, i === index)
      if (tileFont === font) return
      const ctx = tile.getContext('2d')
      ctx.clearRect(0, 0, tile.width, tile.height)
      paint(ctx, get(cp, variant), 0, 0, tile.width, tile.height, '#65efdb')
    })
    tileFont = font
    modes.forEach((button, i) => pressed(button, i === mode))
  }
  modes.forEach((button, i) => (button.onclick = () => draw(index, i)))
  el('font').onchange = () => {
    measuredFont = +el('font').value
    draw(index, mode)
  }
  el('size').oninput =
    el('cell').oninput =
    el('redraw').onclick =
      () => draw(index, mode)
  el('reset').onclick = () => {
    el('size').value = 36
    el('cell').value = 22
    measuredFont = 0
    draw(index, AWARE)
  }
  window.addEventListener('keydown', (event) => {
    if (
      document.getElementById('ratatui').hidden ||
      document.querySelector('dialog[open]') ||
      event.target.matches('select,input') ||
      event.altKey ||
      event.metaKey ||
      event.ctrlKey
    )
      return
    const step =
      event.key === 'ArrowLeft' ? -1 : event.key === 'ArrowRight' ? 1 : 0
    if (!step) return
    event.preventDefault()
    draw((index + step + samples.length) % samples.length, mode)
  })
  draw(index, mode)
}
