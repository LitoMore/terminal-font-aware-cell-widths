import { layoutScene, hitTest } from './scenes.js'
import { player } from './player.js'

const $ = (id) => document.getElementById(id)
const scenes = {
  player: {
    title: 'Sideband',
    label: 'Tape deck',
    intro:
      'Inspect a music player made of characters or listen to three original tracks.',
    hint: 'The cover stacks twelve 24-column characters. Each two-column spectrum glyph connects two neighboring frequency bands.',
    targets: [
      ['Cover art', 'cover5'],
      ['Spectrum', 'wave'],
      ['Play button', 'play'],
      ['Divider', 'jewel7'],
    ],
  },
  agents: {
    title: 'Relay',
    label: 'Agent console',
    intro:
      'Inspect the characters in a release pipeline and its activity charts.',
    hint: 'Each activity trace is a single ten-column character. Horizontal rules use several characters between junctions.',
    targets: [
      ['Activity', 'trace3'],
      ['Table rule', 'rule16'],
      ['Junction', 'cross'],
      ['Progress', 'step'],
    ],
  },
  specimens: {
    title: 'Specimens',
    label: 'Vertical placement',
    intro:
      'Compare the same three frame outlines at baseline, center and full height.',
    hint: 'The baseline wordmarks use Simple Icons Caps. Center and fill use Simple Icons Grid. Only the full-height frame joins across rows.',
    targets: [
      ['Baseline', 'frame1'],
      ['Center', 'frame4'],
      ['Fill', 'frame7'],
    ],
  },
  dividers: {
    title: 'Specimens',
    label: 'Ornament Mono',
    intro: 'Select any divider to see how far one character can reach.',
    hint: 'Every divider copies as one character, including the entire Horizon ornament.',
    targets: [
      ['Laurel', 'Laurel'],
      ['Pulse', 'Pulse'],
      ['Braid', 'Braid'],
      ['Horizon', 'Horizon'],
    ],
  },
  fleet: {
    title: 'Starfall',
    label: 'Full scene',
    intro:
      'Inspect the fighter, projectiles and both bosses in a frozen frame.',
    hint: 'The fighter stacks four 13-column glyphs. Select a row of the boss to compare its construction with the fighter.',
  },
  loom: {
    title: 'Borders',
    label: 'Loom',
    intro: 'Compare five border lengths and inspect each band of the ornament.',
    hint: 'Each band spans 64 columns. Inspect the 65-column border to see where its pieces meet.',
  },
}

export function gallery({
  data,
  get,
  wasm,
  paint,
  inspect,
  button,
  pressed,
  rect,
}) {
  const canvas = $('scene')
  const outlineToggle = $('outlines')
  const c = canvas.getContext('2d')
  const cell = 22
  let lines, visible, active, height, hover
  let boss = 'carrier'
  const music = player(
    data,
    (screen, waveOnly) => {
      if (waveOnly) {
        // Keep the album art, controls and text intact between time updates.
        const rows = []
        rows[9] = screen.rows[9]
        lines[9] = layoutScene({ ...screen, rows }, data.points, get, wasm)[9]
        draw([lines[9]])
        return
      }
      active = hover = null
      lines = layoutScene(screen, data.points, get, wasm)
      canvas.classList.add('listening')
      canvas.setAttribute(
        'aria-label',
        'Sideband. Space toggles playback. Left and right seek five seconds. Up and down switch tracks.',
      )
      draw()
    },
    () => show('player'),
  )

  $('music-map').onclick = music.map
  $('listen').onclick = music.listen

  function draw(rows = lines) {
    const outlines = outlineToggle.checked
    if (rows === lines) c.clearRect(0, 0, canvas.width, canvas.height)
    for (const parts of rows) {
      for (const part of parts) {
        const { name, glyph, start, line, cols, bg, fg, scale, mode } = part
        const x = start * cell,
          y = line * height,
          w = cols * cell
        c.fillStyle = bg
        c.fillRect(x, y, w, height)
        if (part === active || part === hover) {
          c.fillStyle = part === active ? '#37edcf40' : '#e0effa22'
          c.fillRect(x, y, w, height)
        }
        if (!name) {
          c.fillStyle = fg
          c.textAlign = 'center'
          c.textBaseline = 'middle'
          c.font =
            (part.bold ? 'bold ' : '') + '35px Menlo, Consolas, monospace'
          c.fillText(part.text, x + cell / 2, y + height / 2, cell)
        } else if (mode === 'fill') {
          paint(c, glyph, x, y, w, height, fg)
        } else {
          const baseline =
            mode === 'baseline'
              ? 36
              : (height + (glyph.top + glyph.bottom) * scale) / 2
          c.save()
          c.translate(
            x + wasm.inset(glyph.ink * scale, cell, cols) - glyph.left * scale,
            y + baseline,
          )
          c.scale(scale, -scale)
          c.fillStyle = fg
          c.fill(glyph.path)
          c.restore()
        }
        if (outlines && name)
          rect(c, x + 1, y + 1, w - 2, height - 2, '#b6d8f05c', null, 2)
      }
    }
    for (const p of [hover, active]) {
      if (!p) continue
      if (p === active)
        rect(
          c,
          p.start * cell + 1,
          p.line * height + 1,
          p.cols * cell - 2,
          height - 2,
          '#051a26',
          null,
          7,
        )
      rect(
        c,
        p.start * cell + 1,
        p.line * height + 1,
        p.cols * cell - 2,
        height - 2,
        p === active ? '#65efdb' : '#e3f6ff',
        null,
        4,
      )
    }
  }
  function select(part) {
    if (!part) return
    active = part
    const pane = canvas.parentElement
    const unit = canvas.clientWidth / 84
    if (
      part.start * unit < pane.scrollLeft ||
      (part.start + part.cols) * unit > pane.scrollLeft + pane.clientWidth
    )
      pane.scrollLeft =
        (part.start + part.cols / 2) * unit - pane.clientWidth / 2
    const levels = part.name?.startsWith('wavePair')
      ? part.name.slice(-2).split('').join(' / ') + ' · '
      : ''
    $('scene-status').textContent =
      levels +
      part.code +
      ' · ' +
      part.cols +
      (part.cols === 1 ? ' column' : ' columns')
    draw()
    inspect(canvas, part.line, visible[part.line], part, select, step)
    for (const b of $('targets').children)
      if (b.targetPart) pressed(b, b.targetPart === part)
  }
  function step(delta) {
    let i = active.line
    do i = (i + delta + visible.length) % visible.length
    while (!visible[i].length)
    const col = active.start + (active.cols - 1) / 2
    const distance = (p) =>
      Math.max(p.start - col, col - (p.start + p.cols - 1), 0)
    select(visible[i].reduce((a, b) => (distance(a) <= distance(b) ? a : b)))
  }
  function move(key) {
    if (key === 'arrowup' || key === 'arrowdown')
      return step(key === 'arrowup' ? -1 : 1)
    const line = visible[active.line]
    select(line[line.indexOf(active) + (key === 'arrowleft' ? -1 : 1)])
  }
  function locate(e) {
    const box = canvas.getBoundingClientRect()
    return hitTest(
      visible[
        Math.floor(((e.clientY - box.top) * visible.length) / box.height)
      ],
      ((e.clientX - box.left) * canvas.width) / box.width / cell,
    )
  }
  canvas.onclick = (e) => {
    if (!music.open) return select(locate(e))
    const box = canvas.getBoundingClientRect()
    music.action(
      ((e.clientX - box.left) * 84) / box.width,
      Math.floor(((e.clientY - box.top) * lines.length) / box.height),
    )
  }
  canvas.onpointermove = (e) => {
    if (music.open || e.pointerType === 'touch') return
    const part = locate(e)
    if (hover !== part) {
      hover = part
      draw()
    }
  }
  canvas.onpointerleave = () => {
    hover = null
    draw()
  }
  outlineToggle.onchange = () => draw()

  $('zoom').onclick = () => {
    const zoom = canvas.classList.toggle('zoomed')
    $('zoom').textContent = zoom ? 'Fit' : 'Zoom'
    select(active)
  }

  function show(page, style, changeStyle, first = 0) {
    canvas.classList.remove('listening')
    const config = scenes[page]
    const key =
      page === 'specimens'
        ? 'alignment'
        : page === 'fleet'
          ? boss
          : page === 'loom'
            ? style
            : page
    const screen = page === 'player' ? music.screen() : data.scenes[key]
    lines = layoutScene(screen, data.points, get, wasm)
    visible = lines.map((parts) => parts.filter((p) => p.text !== ' '))
    height = screen.height
    canvas.height = screen.rows.length * height
    canvas.parentElement.style.background = '#' + screen.bg
    hover = null
    $('inspector').hidden = false
    $('scene-layout').append($('inspector'))
    $('target-label').textContent = page === 'loom' ? 'BORDER STYLE' : 'INSPECT'
    $('scene-title').textContent = config.title
    $('scene-label').textContent = config.label.toUpperCase()
    $('scene-description').textContent = config.intro
    $('scene-hint').textContent = config.hint
    let targets = config.targets
    if (page === 'player') {
      pressed($('music-map'), true)
      pressed($('listen'), false)
    } else if (page === 'fleet') {
      targets = [
        ['Fighter', 'falcon2'],
        ['Missile', 'missile'],
        ['Boss', boss === 'carrier' ? 'core8' : 'dragon6'],
      ]
    }
    $('targets').replaceChildren()
    const parts = visible.flat()
    if (page === 'loom') {
      for (const title of Object.keys(data.borders))
        pressed(
          button('targets', title, () => changeStyle(title)),
          title === style,
        )
      select(visible[5].find((p) => p.cols === 64))
      return
    }
    const samples = targets.map(([title, name]) => {
      const part = parts.find(
        (p) =>
          p.name === name || (name === 'wave' && p.name?.startsWith('wave')),
      )
      if (!part) throw Error('Missing sample ' + name)
      button('targets', title, () => select(part)).targetPart = part
      return part
    })
    if (page === 'fleet')
      button('targets', boss === 'carrier' ? 'Bone Wyrm' : 'Sun Eater', () => {
        boss = boss === 'carrier' ? 'dragon' : 'carrier'
        show(page, style, changeStyle, 2)
      })
    select(samples[first])
  }
  return { show, move, music }
}
