// Gallery screens use the native 1:2 grid. Specimens model Menlo at 36 px
// with a 22 px advance, a 49 px line and a shared baseline.
export function layoutScene(screen, points, get, wasm) {
  const names = new Map(Object.entries(points).map(([k, cp]) => [cp, k]))
  const rows = screen.rows.map((runs, line) => {
    const parts = []
    for (const [x, text, fg, bg, bold] of runs) {
      let start = x
      for (const char of text) {
        const cp = char.codePointAt(0)
        const name = names.get(cp)
        if (!name && cp >= 0xe000) throw Error('Unknown glyph ' + cp)
        const caps = cp === 0xea76 || cp === 0xea7a
        const glyph = name ? get(name, caps) : null
        const mode =
          caps || (cp >= 0xe110 && cp <= 0xe112)
            ? 'baseline'
            : cp <= 0xe108 ||
                (cp >= 0xe113 && cp <= 0xe115) ||
                cp === 0xe120 ||
                cp === 0xe121
              ? 'center'
              : 'fill'
        const scale = !glyph
          ? 1
          : mode === 'fill'
            ? screen.height / (glyph.asc - glyph.desc)
            : 36 / glyph.em
        const cols = glyph ? wasm.columns(glyph.ink * scale, 22, 0) : 1
        // The native screens lay down background spaces before drawing labels.
        for (let i = parts.length - 1; i >= 0; i--) {
          const old = parts[i]
          if (old.start < start + cols && old.start + old.cols > start)
            parts.splice(i, 1)
        }
        parts.push({
          line,
          start,
          cols,
          name,
          glyph,
          mode,
          scale,
          text: char,
          code: 'U+' + cp.toString(16).toUpperCase().padStart(4, '0'),
          fg: '#' + fg,
          bg: '#' + bg,
          bold,
        })
        start += cols
      }
    }
    return parts.sort((a, b) => a.start - b.start)
  })
  return rows
}

export function hitTest(parts, col) {
  return parts?.find((p) => p.start <= col && col < p.start + p.cols)
}

// Tint the cells before painting the glyph. Draw the frame last so that
// adjoining backgrounds can't cover its edges.
export function tintSpan(c, x, y, w, h, active) {
  c.fillStyle = active ? '#37edcf40' : '#e0effa22'
  c.fillRect(x, y, w, h)
}

export function frameSpan(c, x, y, w, h, active, scale = 1) {
  if (active) {
    c.strokeStyle = '#051a26'
    c.lineWidth = 7 * scale
    c.strokeRect(x + 1, y + 1, w - 2, h - 2)
  }
  c.strokeStyle = active ? '#65efdb' : '#e3f6ff'
  c.lineWidth = 4 * scale
  c.strokeRect(x + 1, y + 1, w - 2, h - 2)
}

export function describe(part) {
  if (!part.name) return 'Text'
  const stem = part.name.replace(/\d.*/, '')
  const names = {
    cover: 'Cover art',
    wave: 'Waveform',
    wavePair: 'Spectrum',
    trace: 'Activity',
    rule: 'Rule',
    wire: 'Wire',
    vine: 'Vine',
    jewel: 'Jewel',
    step: 'Progress',
    empty: 'Empty',
    spark: 'Spark',
    flight: 'Pilot',
    scan: 'Auditor',
    code: 'Builder',
    stack: 'Scout',
    prev: 'Previous',
    disc: 'Record',
    nw: 'Corner',
    ne: 'Corner',
    sw: 'Corner',
    se: 'Corner',
    tee: 'Junction',
    cross: 'Junction',
    base: 'Junction',
    east: 'Junction',
    west: 'Junction',
    left: 'End cap',
    right: 'End cap',
    falcon: 'Fighter',
    dragon: 'Bone Wyrm',
    carrierWing: 'Wing',
    carrier: 'Upper hull',
    port: 'Port hull',
    rim: 'Outer rim',
    hull: 'Hull',
    core: 'Reactor',
    engine: 'Engine',
    frame: 'Frame',
    candy: 'Candy Orbit',
    circuit: 'Power Bus',
    rose: 'Rose Window',
    centerAMD: 'AMD',
    centerAMG: 'AMG',
    fillAMD: 'AMD',
    fillAMG: 'AMG',
  }
  if (/scroll|east\d|west\d/.test(part.name)) return 'Border'
  return names[stem] || stem[0].toUpperCase() + stem.slice(1)
}
