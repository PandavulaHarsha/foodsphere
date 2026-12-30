export function SoundButton({ allowed, muted, toggle }: { allowed: boolean; muted: boolean; toggle: () => void }) {
  return (
    <button className={allowed ? 'link' : 'sound-off'} onClick={toggle}>
      {!allowed ? '🔕 Turn sound on' : muted ? '🔕 Sound off' : '🔔 Sound on'}
    </button>
  )
}
