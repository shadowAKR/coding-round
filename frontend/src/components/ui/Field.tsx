import type { InputHTMLAttributes } from 'react'

export function Field({ label, hint, ...rest }: InputHTMLAttributes<HTMLInputElement> & { label: string; hint?: string }) {
  return (
    <label className="block text-sm font-medium">
      {label}
      <input className="mt-1 block w-full rounded-md border border-line bg-white px-3 py-2 font-normal" {...rest} />
      {hint && <span className="mt-1 block text-xs font-normal text-ink/60">{hint}</span>}
    </label>
  )
}
