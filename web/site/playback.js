// Index by time only. Within each frame, the same locations always represent
// the same frequencies, from bass at the left to treble at the right.
export function spectrumAt(track, time) {
  const frame = Math.max(0, Math.floor(time * track.rate))
  return track.spectrum[Math.min(frame, track.spectrum.length - 1)]
}

// Update the native Sideband text runs. The same runs feed playback and inspection.
export function playbackScreen(data, index, time, track, playing) {
  const source = data.scenes[index ? 'player' + index : 'player']
  const rows = source.rows.slice()
  const glyph = (name) => String.fromCodePoint(data.points[name])
  const gold = 'ffba64'
  const fraction = Math.min(1, Math.max(0, time / track.seconds))
  const done = Math.floor(47 * fraction)
  function rule(length) {
    let text = ''
    for (const n of [32, 16, 8, 4, 2, 1]) {
      if (length >= n) {
        text += glyph('rule' + n)
        length -= n
      }
    }
    return text
  }
  const levels = spectrumAt(track, time)
  rows[9] = rows[9].map((run) => {
    const x = run[0]
    if (x < 31) return run
    const i = (x - 31) / 2
    return [x, glyph('wavePair' + levels.slice(i, i + 2)), 'ff8175', source.bg]
  })
  rows[10] = [
    ...rows[10].filter((r) => r[0] < 31),
    [31, rule(done), gold, source.bg],
    [31 + done, glyph('spark'), gold, source.bg],
    [32 + done, rule(47 - done), '62536e', source.bg],
  ]
  rows[11] = rows[11].map((run) =>
    run[0] === 31 ? [31, stamp(time), gold, source.bg] : run,
  )
  rows[14] = rows[14].map((run) =>
    run[0] === 38
      ? [38, glyph(playing ? 'pause' : 'play'), gold, source.bg]
      : run,
  )
  return { ...source, rows }
}

export function stamp(time) {
  return (
    Math.floor(time / 60) + ':' + String(Math.floor(time) % 60).padStart(2, '0')
  )
}
