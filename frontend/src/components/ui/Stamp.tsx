/** Who has a task, at a glance: an empty box waits for a stamp, a filled one is yours. */
export function Stamp({ name, mine = false, done = false }: { name: string | null; mine?: boolean; done?: boolean }) {
  const letters = (name ?? '').split(/\s+/).filter(Boolean).map((word) => [...word][0])
  const initials = (letters.length > 1 ? letters[0] + letters[letters.length - 1] : [...(name ?? '')].slice(0, 2).join('')).toUpperCase()
  const look = done
    ? 'border-line bg-line text-muted line-through'
    : !name ? 'border-dashed border-edge' : mine ? 'border-post bg-post text-white' : 'border-ink bg-white'
  return (
    <span aria-hidden="true" className={`grid h-10 w-8.5 shrink-0 place-items-center rounded-[3px] border-2 text-[13px] font-bold ${look}`}>
      {initials || (done ? '✓' : '')}
    </span>
  )
}
