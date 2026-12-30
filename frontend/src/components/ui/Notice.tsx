import type { ReactNode } from 'react'

export function Notice({ children, onClose }: { children: ReactNode; onClose?: () => void }) {
  return (
    <div role="alert" className="flex items-start gap-3 rounded-md bg-flag-soft px-3 py-2 text-sm text-flag">
      <span className="flex-1">{children}</span>
      {onClose && <button type="button" onClick={onClose} className="font-medium underline">Close</button>}
    </div>
  )
}
