import wasmURL from './generated/terminal-font-aware-cell-widths.wasm?url'
import manifestURL from './generated/demo.json?url'

export async function load() {
  let current
  const commands = [
    ['moveTo', 2],
    ['lineTo', 2],
    ['quadraticCurveTo', 4],
    ['bezierCurveTo', 6],
    ['closePath', 0],
  ]
  function draw(op, ...args) {
    const [method, n] = commands[op]
    current[method](...args.slice(0, n))
  }
  async function request(url) {
    const r = await fetch(url)
    if (!r.ok) throw new Error('HTTP ' + r.status)
    return r
  }
  const [{ instance }, data] = await Promise.all([
    request(wasmURL)
      .then((r) => r.arrayBuffer())
      .then((b) => WebAssembly.instantiate(b, { canvas: { draw } })),
    request(manifestURL).then((r) => r.json()),
  ])
  const wasm = instance.exports,
    cache = new Map()
  function get(name, variant = false) {
    const code = variant === 'code7'
    const caps = variant === true
    const key = code ? 'code7:' + name : caps ? 'caps:' + name : name
    if (cache.has(key)) return cache.get(key)
    const cp = typeof name === 'number' ? name : data.points[name]
    current = new Path2D()
    const outline = code ? wasm.code_outline : caps ? wasm.caps_outline : wasm.outline
    if (!cp || !outline(cp)) throw new Error('Missing glyph ' + name)
    const [left, right, top, bottom, asc, desc, em] = Array.from(
      { length: 7 },
      (_, i) => wasm.metric(i),
    )
    const ink = right - left
    const cols = wasm.columns(ink, (asc - desc) / 2, 0)
    const g = {
      cp,
      path: current,
      left,
      right,
      top,
      bottom,
      asc,
      desc,
      em,
      ink,
      cols,
      code: 'U+' + cp.toString(16).toUpperCase(),
      text: String.fromCodePoint(cp),
    }
    cache.set(key, g)
    return g
  }
  // The filled specimen has a 1:2 grid. Center both the visible width and
  // the design height so adjacent rows meet at their original baselines.
  function paint(ctx, name, x, y, w, h, color, fitInk = false) {
    const g = typeof name === 'string' ? get(name) : name
    const high = fitInk ? g.top : g.asc,
      low = fitInk ? g.bottom : g.desc
    const scale = Math.min(w / g.ink, h / (high - low))
    ctx.save()
    ctx.translate(
      x + wasm.inset(g.ink * scale, w, 1) - g.left * scale,
      y + h / 2 + ((low + high) * scale) / 2,
    )
    ctx.scale(scale, -scale)
    ctx.fillStyle = color
    ctx.fill(g.path)
    ctx.restore()
  }
  function row(names) {
    let total = 0
    return names.map((name) => {
      const cols = get(name).cols,
        start = total
      total += cols
      return { name, cols, start }
    })
  }
  return { data, wasm, get, paint, row }
}
