// Simulate a single layout pass in the native demo's 22 x 44 reference grid.
export function querySamples(get, wasm) {
  return [
    ['ASCII', 'A', 1],
    ['CJK', '中', 2],
    ['AMD', 'AMD'],
    ['AMG', 'AMG'],
    ['Laurel', 'Laurel'],
    ['Candy', 'candyscroll11'],
    ['Rule', 'rule16'],
    ['Go', 'Go'],
  ].map(([name, key, standard]) => {
    const g = standard ? null : get(key)
    const scale =
      g && (g.cp >= 0xe200 && g.cp < 0xe400 ? 44 / (g.asc - g.desc) : 36 / g.em)
    const width = standard || wasm.columns(g.ink * scale, 22, 0)
    return {
      name,
      key,
      g,
      scale,
      width,
      local: standard || 1,
      cp: g?.cp ?? key.codePointAt(0),
    }
  })
}

export function editPlan(width, estimate, action) {
  // Start with A<glyph>END. An edit within the glyph invalidates its entire span.
  const gap = width - estimate
  if (action === 'delete') return { glyph: false, tail: 'END', offset: gap }
  if (action === 'redraw') return { glyph: !gap, tail: 'NEW', offset: estimate }
  return { glyph: true, tail: 'END', offset: width, caret: gap }
}

export function queryDemo({ data, wasm, get }) {
  const $ = (id) => document.getElementById(id)
  const rows = querySamples(get, wasm)
  let selected = rows[2],
    action = 'back'
  const cell = 10
  function span(content, cls = '') {
    const el = document.createElement('span')
    el.textContent = content
    el.className = cls
    return el
  }
  function glyph(row) {
    const { g, width, key, scale } = row
    if (!g) {
      const el = span(key, 'query-text')
      el.style.width = 'calc(' + width + ' * var(--unit))'
      return el
    }
    const canvas = document.createElement('canvas')
    canvas.width = 22 * width
    canvas.height = 44
    canvas.style.width = 'calc(' + width + ' * var(--unit))'
    const ctx = canvas.getContext('2d')
    ctx.translate(
      canvas.width / 2 - (scale * (g.left + g.right)) / 2,
      22 + (scale * (g.top + g.bottom)) / 2,
    )
    ctx.scale(scale, -scale)
    ctx.fillStyle = '#e5eef7'
    ctx.fill(g.path)
    return canvas
  }
  function edit() {
    const { name, cp, local, width } = selected
    $('query-title').textContent =
      name + ' · U+' + cp.toString(16).padStart(4, '0').toUpperCase()
    for (const b of $('operations').children)
      b.setAttribute('aria-pressed', b.dataset.action === action)
    for (const [i, b] of [...$('query-rows').children].entries())
      b.setAttribute('aria-pressed', rows[i] === selected)
    $('query-edit').replaceChildren()
    for (const [label, n] of [
      ['Local', local],
      ['Query', width],
    ]) {
      const plan = editPlan(width, n, action)
      const box = span('', 'edit-box')
      const line = span('A', 'edit-line')
      if (plan.glyph) line.append(glyph(selected))
      const tail = span(plan.tail)
      tail.style.left = (plan.offset + 1) * cell + 'px'
      line.append(tail)
      if (plan.caret !== undefined) {
        const caret = span('', 'edit-caret')
        caret.style.left = (plan.caret + 1) * cell + 'px'
        line.append(caret)
      }
      if (action === 'redraw' && n < width - 2) {
        const rest = span('END'.slice(Math.max(0, n + 3 - width)))
        rest.style.left = (Math.max(width, n + 3) + 1) * cell + 'px'
        line.append(rest)
      }
      box.append(span(label), line)
      $('query-edit').append(box)
    }
    const gap = width - local
    const reason = {
      back:
        'Moving back by ' +
        (local + 3) +
        ' columns lands inside the glyph. Moving back by ' +
        (width + 3) +
        ' reaches its first cell.',
      delete:
        'Deleting one column clears the glyph but leaves a gap of ' +
        gap +
        ' cells. Deleting all ' +
        width +
        ' brings END next to A.',
      redraw:
        'The local estimate writes NEW inside the glyph and erases it. The query places NEW exactly over END.',
    }
    $('query-result').textContent = gap
      ? reason[action]
      : 'Both methods agree on the width. The edit lands at the same column.'
  }
  for (const row of rows) {
    const b = document.createElement('button')
    b.className = 'query-grid'
    b.setAttribute(
      'aria-label',
      row.name + ', local ' + row.local + ', query ' + row.width + ' cells',
    )
    b.append(span(row.name))
    for (const n of [row.local, row.width]) {
      const track = span('', 'query-track')
      const end = span(String(n), 'query-end')
      end.style.marginLeft = 'calc(' + (19 - n) + ' * var(--unit))'
      track.append(glyph(row), end)
      b.append(track)
    }
    b.onclick = () => {
      selected = row
      edit()
    }
    $('query-rows').append(b)
  }
  for (const b of $('operations').children)
    b.onclick = () => {
      action = b.dataset.action
      edit()
    }
  const hull = get(data.rows[0][0][0][0])
  const batch = [...rows, { cp: hull.cp, width: hull.cols }]
  $('query-batch').querySelector('pre').textContent =
    'kitty-query-glyph_width:1:c0ffee00:' +
    batch.map((r) => r.cp.toString(16)).join(',') +
    '\n' +
    batch.map((r) => r.width).join(',')
  edit()
}
