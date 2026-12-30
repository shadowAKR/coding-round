import type { ReactNode } from 'react'

export function Notice({ children, onClose }: { children: ReactNode; onClose?: () => void }) {
  return (
    <div role="alert" className="flex items-start gap-3 rounded bg-alarm-soft px-3.5 py-2.5 text-sm font-medium text-alarm">
      <span className="flex-1">{children}</span>
      {onClose && <button type="button" onClick={onClose} className="font-semibold underline">Close</button>}
    </div>
  )
}
