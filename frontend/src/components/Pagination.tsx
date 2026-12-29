type Props = { page: number; pages: number; onChange: (page: number) => void }

export function Pagination({ page, pages, onChange }: Props) {
  if (pages <= 1) return null

  const go = (next: number) => {
    onChange(next)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  return (
    <nav className="pagination" aria-label="Pages">
      <button disabled={page <= 1} onClick={() => go(page - 1)}>
        Previous
      </button>
      {Array.from({ length: pages }, (_, index) => index + 1).map((number) => (
        <button key={number} aria-current={number === page ? 'page' : undefined} onClick={() => go(number)}>
          {number}
        </button>
      ))}
      <button disabled={page >= pages} onClick={() => go(page + 1)}>
        Next
      </button>
    </nav>
  )
}
