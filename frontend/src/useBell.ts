import { useEffect, useRef, useState } from 'react'
import { useToast } from './toast-context'

// Browsers play sound only after the person has clicked or pressed a key on the site.
let audio: AudioContext | undefined
function unlock() {
  audio ??= new AudioContext()
  if (audio.state === 'suspended') audio.resume().catch(() => {})
  return audio
}

function ring() {
  if (!audio || audio.state !== 'running') return
  // Three short rising notes, like a counter bell.
  for (const [delay, pitch] of [[0, 880], [0.25, 1175], [0.5, 1568]]) {
    const tone = audio.createOscillator()
    const volume = audio.createGain()
    const start = audio.currentTime + delay
    tone.type = 'triangle'
    tone.frequency.value = pitch
    volume.gain.setValueAtTime(0.8, start)
    volume.gain.exponentialRampToValueAtTime(0.001, start + 0.6)
    tone.connect(volume).connect(audio.destination)
    tone.start(start)
    tone.stop(start + 0.6)
  }
}

const RING_EVERY_MS = 6000

// Rings while `count` is above zero, and says so when it goes up.
export function useBell(count: number | undefined, message: string) {
  const [muted, setMuted] = useState(false)
  // False while the browser is still holding sound back.
  const [allowed, setAllowed] = useState(false)
  const toast = useToast()
  const before = useRef<number | null>(null)
  const waiting = !!count

  useEffect(() => {
    const enable = () => {
      const context = unlock()
      context.onstatechange = () => setAllowed(context.state === 'running')
      setAllowed(context.state === 'running')
    }
    // Works straight away if the person already clicked, for example to log in.
    enable()
    window.addEventListener('pointerdown', enable)
    window.addEventListener('keydown', enable)
    return () => {
      window.removeEventListener('pointerdown', enable)
      window.removeEventListener('keydown', enable)
    }
  }, [])

  useEffect(() => {
    if (count === undefined) return
    if (before.current !== null && count > before.current) toast(`🔔 ${message}`)
    before.current = count
    // The number also shows on the browser tab, for when another tab is in front.
    document.title = count ? `(${count}) ${message} · FoodSphere` : 'FoodSphere'
  }, [count, message, toast])

  useEffect(() => {
    if (!waiting || muted || !allowed) return
    ring()
    const timer = setInterval(ring, RING_EVERY_MS)
    return () => clearInterval(timer)
  }, [waiting, muted, allowed])

  useEffect(() => () => void (document.title = 'FoodSphere'), [])

  const toggle = () => {
    unlock()
    if (!allowed) setMuted(false)
    else {
      setMuted(!muted)
      if (muted) ring()
    }
  }

  return { allowed, muted, toggle }
}
