import { useEffect, useRef, useState } from 'react'
import { useToast } from '../toast-context'
import type { OwnerOrders } from '../types'
import { useLoad } from '../useLoad'

// Browsers allow sound only after the person has clicked or tapped the page.
let audio: AudioContext | undefined
const unlock = () => {
  audio ??= new AudioContext()
  if (audio.state === 'suspended') audio.resume()
}

function chime() {
  if (!audio || audio.state !== 'running') return
  for (const [delay, pitch] of [[0, 880], [0.2, 1175]]) {
    const tone = audio.createOscillator()
    const volume = audio.createGain()
    const start = audio.currentTime + delay
    tone.frequency.value = pitch
    volume.gain.setValueAtTime(0.3, start)
    volume.gain.exponentialRampToValueAtTime(0.001, start + 0.4)
    tone.connect(volume).connect(audio.destination)
    tone.start(start)
    tone.stop(start + 0.4)
  }
}

// Watches for new orders on every restaurant page.
export function NewOrderAlert() {
  const { data } = useLoad<OwnerOrders>('/owner/orders?tab=new&page_size=1', 5000)
  const [sound, setSound] = useState(true)
  const toast = useToast()
  const before = useRef<number | null>(null)
  const count = data?.counts.new

  useEffect(() => {
    window.addEventListener('pointerdown', unlock)
    return () => window.removeEventListener('pointerdown', unlock)
  }, [])

  useEffect(() => {
    if (count === undefined) return
    if (before.current !== null && count > before.current) {
      toast('🔔 New order received')
      if (sound) chime()
    }
    before.current = count
    // The number also shows on the browser tab, for when another tab is in front.
    document.title = count ? `(${count}) New order · FoodSphere` : 'FoodSphere'
  }, [count, sound, toast])

  useEffect(() => () => void (document.title = 'FoodSphere'), [])

  return (
    <button
      className="link"
      aria-pressed={sound}
      onClick={() => {
        unlock()
        setSound(!sound)
        if (!sound) chime()
      }}
    >
      {sound ? '🔔 Sound on' : '🔕 Sound off'}
    </button>
  )
}
