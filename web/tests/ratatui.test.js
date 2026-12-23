import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { frame } from '../site/ratatui.js'

const bytes = readFileSync(
  new URL(
    '../site/generated/terminal-font-aware-cell-widths.wasm',
    import.meta.url,
  ),
)
async function load() {
  const { instance } = await WebAssembly.instantiate(bytes, {
    canvas: { draw() {} },
  })
  return instance.exports
}

test('Ratatui measures the same outlines as Width lab before placing B', async () => {
  const w = await load()
  assert.equal(w.tui_count(), 8)
  for (let i = 0; i < w.tui_count(); i++) {
    const cp = w.tui_sample(i, 0)
    for (const font of [0, 1]) {
      assert.ok(font ? w.code_outline(cp) : w.outline(cp))
      const ink = w.metric(1) - w.metric(0)
      const em = w.metric(6)
      for (const [size, cell] of [
        [36, 22],
        [20, 32],
        [60, 10],
        [48, 14],
      ]) {
        const width = Math.ceil((ink * size) / em / cell)
        const cells = frame(w, i, 0, font, size, cell)
        assert.equal(cells[1].width, width)
        assert.equal(cells[1].symbol, String.fromCodePoint(cp))
        assert.equal(cells[width + 1].symbol, 'B')
        assert.equal(
          cells
            .map((c) => c.symbol)
            .join('')
            .replaceAll(' ', ''),
          'A' + String.fromCodePoint(cp) + 'B',
        )
      }
    }
  }
})

test('The four policies distinguish measured ink, advance, fixed width and text', async () => {
  const w = await load()
  const amg = 7
  const fit = frame(w, amg, 0)
  assert.equal(fit[1].width, 17)
  assert.equal(fit[18].symbol, 'B')
  assert.equal(frame(w, amg, 0, 1)[1].width, 6)
  for (const [i, width] of [1, 2, 3, 4, 5, 6, 7, 7].entries()) {
    assert.equal(w.tui_sample(i, 1), width * w.tui_sample(i, 2))
    for (const [mode, span] of [
      [1, width],
      [2, 2],
    ]) {
      const cells = frame(w, i, mode, 1, 60, 10)
      assert.equal(cells[1].width, span)
      assert.equal(cells[1].symbol, String.fromCodePoint(w.tui_sample(i, 0)))
      assert.equal(cells[span + 1].symbol, 'B')
    }
  }
  assert.equal(
    frame(w, amg, 3)
      .map((c) => c.symbol)
      .join('')
      .trim(),
    'AAMGB',
  )
  assert.throws(() => frame(w, 8, 0))
  assert.throws(() => frame(w, 0, 4))
  assert.throws(() => frame(w, 0, 0, 2))
  assert.throws(() => frame(w, 0, 0, 0, 36, 0))
})

test('Ratatui clears distant suffixes and skips unchanged cells', async () => {
  const w = await load()
  const writes = (...args) =>
    frame(w, ...args).flatMap((cell, x) =>
      cell.changed ? [[x + 1, cell.symbol]] : [],
    )
  const initial = writes(7, 0)
  assert.deepEqual(initial, [
    [1, 'A'],
    [2, '\uea7a'],
    [19, 'B'],
  ])
  assert.deepEqual(writes(7, 0), [])
  assert.deepEqual(writes(4, 0), [
    [2, '\uee86'],
    [7, 'B'],
    [19, ' '],
  ])
  assert.deepEqual(writes(4, 3), [
    [2, 'G'],
    [3, 'o'],
    [4, 'B'],
    [7, ' '],
  ])
  assert.deepEqual(writes(7, 0, 0, 60, 10), [
    [2, '\uea7a'],
    [63, 'B'],
  ])
  assert.deepEqual(writes(7, 0, 0, 60, 10), [])
  assert.deepEqual(writes(7, 1), [
    [2, '\uea7a'],
    [9, 'B'],
    [63, ' '],
  ])
})
