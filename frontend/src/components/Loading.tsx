// Grey card shapes shown while a page is fetching.
export function Loading({ cards = 3, grid = false }: { cards?: number; grid?: boolean }) {
  return (
    <div className={grid ? 'grid' : 'stack'} role="status" aria-label="Loading">
      {Array.from({ length: cards }, (_, index) => (
        <div key={index} className={grid ? 'skeleton tall' : 'skeleton'} />
      ))}
    </div>
  )
}
