import { querySamples, editPlan } from '../site/query.js'
import { promptLayout, promptMetrics } from '../site/prompt.js'
import { playbackScreen, spectrumAt } from '../site/playback.js'
import { layoutScene, hitTest } from '../site/scenes.js'
import { readFileSync, readdirSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import { test } from 'node:test'
import assert from 'node:assert/strict'

const read = (p) => readFileSync(new URL(p, import.meta.url))
const native = JSON.parse(read('../../demo/grid.json'))
const data = JSON.parse(read('../site/generated/demo.json'))
const { instance } = await WebAssembly.instantiate(
  read('../site/generated/terminal-font-aware-cell-widths.wasm'),
  { canvas: { draw() {} } },
)
const w = instance.exports
function glyph(cp) {
  assert.ok(w.outline(cp), 'missing U+' + cp.toString(16))
  return w.metric(1) - w.metric(0)
}
test('Wasm measures the same filled spans as the native font generator', () => {
  const cols = {}
  for (const [name, cp] of Object.entries(data.points)) {
    const width = glyph(cp)
    if (!native[name]) continue
    cols[name] = w.columns(width, (w.metric(4) - w.metric(5)) / 2, 0)
    assert.deepEqual([cp, cols[name]], native[name], name)
  }
  const total = (names) => names.reduce((a, k) => a + cols[k], 0)
  for (const phases of data.rows)
    for (const rows of phases) {
      assert.equal(rows.flat().length, 42)
      for (const row of rows) assert.equal(total(row), 64)
    }
  for (const sequences of Object.values(data.borders)) {
    assert.equal(sequences.length, 75)
    sequences.forEach((names, i) => assert.equal(total(names), i + 4))
  }
})
test('Simple Icons Fit, centering, explicit width and cap', () => {
  for (const [cp, n] of [
    [0xee86, 5],
    [0xea76, 7],
    [0xea7a, 17],
  ]) {
    const ink = (glyph(cp) * 36) / w.metric(6)
    assert.equal(w.columns(ink, 22, 0), n)
    assert.equal(w.columns(ink, 22, 3), 3)
    assert.equal(w.inset(ink, 22, n), (n * 22 - ink) / 2)
    assert.equal(w.inset(ink, 22, 3), 0)
  }
  assert.equal(w.columns(63, 10, 0), 7)
  assert.equal(w.columns(900, 10, 0), 64)
  assert.equal(w.outline(0x20), 0)
})
test('Go stays at five cells as the fixed prompt width changes', () => {
  assert.equal(data.points.Go, 0xee86)
  const go = { ink: glyph(data.points.Go), em: w.metric(6) }
  for (const n of [1, 2, 3]) {
    const { ink, auto, fixed } = promptMetrics(w, go, n)
    assert.ok(ink > 4 * 22 && ink <= 5 * 22)
    assert.equal(auto, 5)
    assert.equal(fixed, n)
  }
})
test('Powerlevel10k fits six selectable icons in each style and project', () => {
  const widths = {
    Ubuntu: 2,
    Folder: 3,
    GitHub: 2,
    Branch: 2,
    Hourglass: 2,
    Go: 5,
    Clock: 2,
  }
  for (const fixed of [0, 1, 2, 3]) {
    const icons = new Map()
    for (const [name, cols] of Object.entries(widths)) {
      const cp = data.points[name]
      const outline = { ink: glyph(cp), em: w.metric(6) }
      const metrics = promptMetrics(w, outline, fixed)
      assert.equal(metrics.auto, cols, name)
      icons.set(String.fromCodePoint(cp), { name, ...metrics })
    }
    for (const project of ['src', 'api']) {
      const samples = data.prompts[project]
      assert.equal(samples.length, 3)
      const missing = project === 'src' ? 'Go' : 'Hourglass'
      const expected = Object.keys(widths).filter((name) => name !== missing)
      for (const sample of samples) {
        for (const columns of [84, 46]) {
          const rows = promptLayout(sample, icons, columns)
          assert.equal(rows.length, columns === 84 ? 2 : 3)
          const found = []
          for (const row of rows) {
            let end = 0
            for (const part of row) {
              assert.ok(part.start >= end)
              end = part.start + part.cols
              assert.ok(end <= columns)
              if (!part.icon) continue
              found.push(part.icon.name)
              assert.equal(part.cols, fixed || widths[part.icon.name])
              for (let x = part.start; x < end; x++)
                assert.equal(hitTest(row, x), part)
            }
          }
          assert.deepEqual(found, expected)
        }
      }
    }
  }
})
test('same keyboard input and tick history as the Python game', () => {
  const py = `
import json
from gallery import Starfall
g=Starfall()
frames=[]
def step(k):
    if k==0: g.tick()
    else:g.key({1:"d",-1:"a",2:" ",3:"p",4:"r",5:"b"}[k])
    frames.append([k,[g.player,g.boss,g.engine,g.hp,g.lives,g.flash,g.blocked,g.hit,["ready","run","pause","win","lost"].index(g.phase),int(g.boss_type=="dragon"),len(g.shots),len(g.drops),*[n for pair in g.shots+g.drops for n in pair]]])
for k in [-1]*11+[2,0,0,0,0,2,0,0,0,0,3,0,3]+[0]*90+[4,5,2,0,5,4]:step(k)
for i in range(150):
    if g.phase=="win":break
    if g.target!=g.player:step(1 if g.target>g.player else -1)
    step(2)
    step(0)
print(json.dumps(frames))`
  const frames = JSON.parse(
    execFileSync('uv', ['run', '--locked', 'python', '-c', py], {
      cwd: new URL('../../demo/', import.meta.url),
    }),
  )
  for (const [key, fields] of frames) {
    if (key === 0) w.tick()
    else w.input(key)
    assert.deepEqual(
      fields.map((_, i) => w.state(i)),
      fields,
    )
  }
  assert.ok(frames.some(([, s]) => s[2] === 2))
  assert.ok(frames.some(([, s]) => s[8] === 4))
  assert.equal(w.state(8), 3)
})
test('Pages assets are hashed and linked relative to index.html', () => {
  const files = readdirSync(
    new URL('../../build/pages/assets/', import.meta.url),
  )
  const html = read('../../build/pages/index.html').toString()
  for (const ext of ['js', 'css', 'json', 'wasm', 'txt']) {
    const file = files.find((f) => f.endsWith('.' + ext))
    assert.match(file, /^[\w-]+-[\w-]{8,}\.\w+$/)
    if (['css', 'js'].includes(ext))
      assert.ok(html.includes('./assets/' + file))
  }
  assert.ok(!html.includes('="/assets/'))
})

test('Pages exposes a consistent share card before JavaScript runs', () => {
  const url = 'https://litomore.github.io/terminal-font-aware-cell-widths/'
  const head = read('../../build/pages/index.html').toString().split('</head>')[0]
  const meta = Object.fromEntries(
    [...head.matchAll(/<meta\s+(?:name|property)="([^"]+)"\s+content="([^"]+)"/g)]
      .map(([, key, value]) => [key, value]),
  )
  const app = JSON.parse(
    head.match(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/)[1],
  )
  assert.ok(head.includes('<link rel="canonical" href="' + url + '"'))
  assert.ok(read('../../build/pages/sitemap.xml').includes('<loc>' + url + '</loc>'))
  assert.equal(app.url, url)
  assert.equal(app.name, head.match(/<title>(.+)<\/title>/)[1])
  assert.equal(app.image, url + 'social-preview.png')
  assert.equal(app.description, meta.description)
  assert.equal(meta['og:url'], url)
  assert.equal(meta['twitter:card'], 'summary_large_image')
  for (const prefix of ['og', 'twitter']) {
    assert.equal(meta[prefix + ':title'], app.name)
    assert.equal(meta[prefix + ':description'], app.description)
    assert.equal(meta[prefix + ':image'], app.image)
    assert.ok(meta[prefix + ':image:alt'])
  }
  const png = read('../../build/pages/social-preview.png')
  assert.deepEqual(png, read('../site/public/social-preview.png'))
  assert.equal(meta['og:image:width'], String(png.readUInt32BE(16)))
  assert.equal(meta['og:image:height'], String(png.readUInt32BE(20)))
})

test('The published notices include the code, fonts, music and icon terms', () => {
  const assets = new URL('../../build/pages/assets/', import.meta.url)
  const file = readdirSync(assets).find((f) => /^notices-.*\.txt$/.test(f))
  assert.ok(file)
  const notices = readFileSync(new URL(file, assets), 'utf8')
  assert.ok(notices.includes('Copyright Dave Gandy 2016'))
  assert.ok(notices.includes('ratatui-core 0.1.2'))
  assert.ok(notices.includes('Code 7'))
  for (const path of [
    '../../LICENSE',
    '../ttf-parser-LICENSE.txt',
    '../../font/OFL.txt',
    '../site/music/NOTICE.txt',
    '../../Resources/SimpleIcons-LICENSE.md',
    '../../Resources/DISCLAIMER.md',
  ]) {
    const text = read(path).toString().replaceAll('\r\n', '\n').trim()
    assert.ok(notices.includes(text), path)
  }
})

function scene(key, screen = data.scenes[key]) {
  function metrics(name, caps) {
    const cp = data.points[name]
    assert.ok((caps ? w.caps_outline : w.outline)(cp), name)
    return {
      ink: w.metric(1) - w.metric(0),
      asc: w.metric(4),
      desc: w.metric(5),
      em: w.metric(6),
    }
  }
  return layoutScene(screen, data.points, metrics, w)
}

test('Every visible scene character owns its measured columns, including both edges', () => {
  for (const key of Object.keys(data.scenes)) {
    for (const line of scene(key)) {
      for (const p of line) {
        assert.ok(p.start >= 0 && p.start + p.cols <= 84, key)
        assert.equal(hitTest(line, p.start), p)
        assert.equal(hitTest(line, p.start + p.cols - 0.01), p)
        assert.notEqual(hitTest(line, p.start + p.cols), p)
        if (native[p.name])
          assert.deepEqual(
            [p.text.codePointAt(0), p.cols],
            native[p.name],
            p.name,
          )
      }
    }
  }
})

test('Sideband, Relay, Loom and both boss scenes retain native character boundaries', () => {
  const player = scene('player')
  for (let i = 0; i < 12; i++) {
    const art = hitTest(player[4 + i], 3)
    assert.equal(art.name, 'cover' + i)
    assert.equal(art.cols, 24)
  }
  assert.equal(player[9].filter((p) => p.name?.startsWith('wave')).length, 24)
  assert.equal(hitTest(player[14], 39).name, 'play')
  assert.equal(hitTest(player[19], 13).text, 'T')
  const relay = scene('agents')
  for (let i = 0; i < 4; i++) {
    const trace = hitTest(relay[8 + i * 2], 47)
    assert.equal(trace.name, 'trace' + i)
    assert.equal(trace.cols, 10)
  }
  for (const style of Object.keys(data.borders)) {
    const loom = scene(style)
    for (const [i, n] of [11, 23, 64, 65, 66].entries())
      assert.deepEqual(
        loom[11 + i].filter((p) => p.name).map((p) => p.name),
        data.borders[style][n - 4],
      )
  }
  for (const boss of ['carrier', 'dragon']) {
    const game = scene(boss)
    assert.equal(hitTest(game[22], 42).name, 'falcon2')
    assert.equal(
      hitTest(game[10], 42).name,
      boss === 'carrier' ? 'core6' : 'dragon6',
    )
  }
})

test('Specimens keep separate faces for cap height, centered and filled wordmarks', () => {
  const rows = scene('alignment')
  const spans = (i) => rows[i].map((p) => p.cols)
  assert.deepEqual(spans(3), [6, 7, 10])
  assert.deepEqual(spans(5), [13, 17, 23])
  for (const i of [8, 9, 10]) assert.deepEqual(spans(i), [15, 15, 20])
  assert.equal(
    scene('dividers')
      .flat()
      .filter((p) => p.glyph).length,
    9,
  )
})

test('Sideband keeps the playhead and both rules inside 48 columns for every track', () => {
  const tracks = JSON.parse(read('../site/music/tracks.json'))
  const files = readdirSync(
    new URL('../../build/pages/assets/', import.meta.url),
  )
  assert.equal(files.filter((f) => f.endsWith('.mp3')).length, tracks.length)
  for (const [i, track] of tracks.entries()) {
    const slug = track.title.toLowerCase().replaceAll(' ', '-')
    assert.ok(files.some((f) => f.startsWith(slug + '-') && f.endsWith('.mp3')))
    assert.equal(track.spectrum.length, track.seconds * track.rate)
    for (const frame of track.spectrum) assert.match(frame, /^[0-9]{25}$/)
    for (let step = 0; step <= 47; step++) {
      const t = Math.min(1, (step + 0.1) / 47) * track.seconds
      const playing = step !== 47
      const frame = playbackScreen(data, i, t, track, playing)
      const rows = scene(null, frame)
      assert.equal(hitTest(rows[14], 38).name, playing ? 'pause' : 'play')
      const rules = rows[10].filter((p) => p.start >= 31)
      assert.equal(
        rules.reduce((total, p) => total + p.cols, 0),
        48,
      )
      assert.equal(hitTest(rules, 31 + step).name, 'spark')
      assert.equal(hitTest(rules, 79), undefined)
      const wave = rows[9].filter((p) => p.start >= 31)
      assert.equal(wave.length, 24)
      const levels = spectrumAt(track, t)
      for (const [j, p] of wave.entries()) {
        assert.equal(p.name, 'wavePair' + levels.slice(j, j + 2))
        assert.equal(p.cols, 2)
        assert.equal(p.fg, '#ff8175')
      }
    }
  }
})

test('Spectrum changes height in place during playback, pauses and seeks', () => {
  const track = {
    rate: 2,
    spectrum: [
      '0'.repeat(25),
      '0'.repeat(8) + '7' + '0'.repeat(16),
      '0'.repeat(8) + '3' + '0'.repeat(16),
    ],
    seconds: 1.5,
  }
  const bars = (time, playing = true) =>
    scene(null, playbackScreen(data, 0, time, track, playing))[9].filter(
      (p) => p.start >= 31,
    )
  const peaks = (time) =>
    bars(time)
      .filter((p) => p.name !== 'wavePair00')
      .map((p) => p.start)
  assert.deepEqual(peaks(0), [])
  assert.deepEqual(peaks(0.5), [45, 47])
  assert.deepEqual(peaks(1), [45, 47])
  assert.equal(bars(0.5)[7].name, 'wavePair07')
  assert.equal(bars(1)[7].name, 'wavePair03')
  assert.deepEqual(bars(0.5, false), bars(0.5))
  assert.deepEqual(bars(track.seconds), bars(1))
})

test('Query simulates the native layout using measured widths for each edit', () => {
  const get = (name) => {
    const ink = glyph(data.points[name])
    return {
      cp: data.points[name],
      ink,
      asc: w.metric(4),
      desc: w.metric(5),
      em: w.metric(6),
    }
  }
  const rows = querySamples(get, w)
  assert.deepEqual(
    rows.map((r) => r.width),
    [1, 2, 7, 17, 19, 11, 16, 5],
  )
  assert.deepEqual(
    rows.map((r) => r.local),
    [1, 2, 1, 1, 1, 1, 1, 1],
  )
  for (const { width, local } of rows) {
    assert.equal(editPlan(width, width, 'back').caret, 0)
    assert.equal(editPlan(width, local, 'back').caret, width - local)
    assert.equal(editPlan(width, width, 'delete').offset, 0)
    assert.equal(editPlan(width, local, 'delete').offset, width - local)
    assert.equal(editPlan(width, width, 'redraw').glyph, true)
    assert.equal(editPlan(width, local, 'redraw').glyph, width === local)
  }
})
