import tidal from './music/tidal-light.mp3?url'
import night from './music/night-crossing.mp3?url'
import shore from './music/far-from-shore.mp3?url'
import tracks from './music/tracks.json'
import { playbackScreen, stamp } from './playback.js'

const $ = (id) => document.getElementById(id)
const sources = [tidal, night, shore]

export function player(data, render, inspect) {
  const audio = $('audio')
  const seek = $('seek')
  let index = 0,
    open = false
  const current = () => tracks[index]
  const screen = () =>
    playbackScreen(data, index, audio.currentTime, current(), !audio.paused)

  let animation, lastFrame
  function animate() {
    if (!open || audio.paused) return
    const frame = Math.floor(audio.currentTime * current().rate)
    if (frame !== lastFrame) {
      lastFrame = frame
      render(screen(), true)
    }
    animation = requestAnimationFrame(animate)
  }
  audio.onplaying = () => {
    cancelAnimationFrame(animation)
    animate()
  }

  function update() {
    if (!open) return
    const time = audio.currentTime
    seek.value = time
    $('elapsed').textContent = stamp(time)
    $('music-toggle').textContent = audio.paused ? 'Play' : 'Pause'
    $('music-status').textContent = audio.error
      ? 'Audio unavailable'
      : audio.paused
        ? 'Paused'
        : 'Playing'
    render(screen())
  }
  function play() {
    audio.play().catch((e) => {
      if (e.name !== 'AbortError' && open)
        $('music-status').textContent = 'Playback failed. Press Play to retry.'
    })
  }
  function load(i) {
    index = (i + tracks.length) % tracks.length
    audio.src = sources[index]
    $('song-name').textContent = current().title
    $('duration').textContent = stamp(current().seconds)
    seek.max = current().seconds
    Array.from($('playlist').children).forEach((b, j) =>
      b.setAttribute('aria-pressed', String(index === j)),
    )
    play()
    update()
  }
  function toggle() {
    if (audio.paused) play()
    else audio.pause()
  }
  function jump(time) {
    audio.currentTime = Math.max(0, Math.min(current().seconds, time))
    update()
  }
  for (const [i, track] of tracks.entries()) {
    const b = document.createElement('button')
    const duration = document.createElement('span')
    b.textContent = track.title
    duration.textContent = stamp(track.seconds)
    b.append(duration)
    b.onclick = () => load(i)
    $('playlist').append(b)
  }
  $('music-toggle').onclick = toggle
  $('previous').onclick = () => load(index - 1)
  $('next').onclick = () => load(index + 1)
  seek.oninput = () => jump(+seek.value)
  $('volume').oninput = () => {
    audio.volume = +$('volume').value
  }
  audio.volume = +$('volume').value
  for (const name of [
    'timeupdate',
    'play',
    'pause',
    'seeked',
    'error',
    'loadedmetadata',
  ])
    audio.addEventListener(name, update)
  audio.onended = () => {
    if (open && index + 1 < tracks.length) load(index + 1)
    else update()
  }
  function close() {
    open = false
    cancelAnimationFrame(animation)
    audio.pause()
    $('deck').hidden = $('transport').hidden = true
    $('shortcuts').hidden = false
  }
  window.addEventListener('pagehide', () => audio.pause())

  function listen() {
    $('scene').focus({ preventScroll: true })
    if (open) return
    open = true
    $('deck').hidden = $('transport').hidden = false
    $('shortcuts').hidden = $('inspector').hidden = true
    $('scene-label').textContent = 'SIDEBAND'
    $('scene-hint').textContent =
      'Bass is on the left and treble on the right. Seek on the line below the spectrum. Switch to Glyph map to freeze and inspect the bars.'
    $('listen').setAttribute('aria-pressed', 'true')
    $('music-map').setAttribute('aria-pressed', 'false')
    if (!audio.src) load(0)
    else {
      play()
      update()
    }
  }
  function map() {
    if (!open) return
    close()
    inspect()
  }
  function action(x, y) {
    if (y >= 19 && y <= 21 && x >= 3 && x < 80) load(y - 19)
    else if (y >= 10 && y <= 11 && x >= 31 && x < 79)
      jump(((x - 31) / 48) * current().seconds)
    else if (y >= 13 && y <= 15 && x >= 29 && x < 50) {
      if (x < 35) load(index - 1)
      else if (x < 43) toggle()
      else load(index + 1)
    }
  }
  function key(k) {
    if (k === ' ') toggle()
    if (k === 'arrowleft') jump(audio.currentTime - 5)
    if (k === 'arrowright') jump(audio.currentTime + 5)
    if (k === 'arrowup') load(index - 1)
    if (k === 'arrowdown') load(index + 1)
  }
  return {
    screen,
    listen,
    map,
    close,
    action,
    key,
    get open() {
      return open
    },
  }
}
