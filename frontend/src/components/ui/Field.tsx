import { useId, type InputHTMLAttributes } from 'react'

export const inputStyle = 'rounded border border-edge bg-white px-3 py-2 font-normal'

export function Field({ label, hint, error, className = '', ...rest }:
  InputHTMLAttributes<HTMLInputElement> & { label: string; hint?: string; error?: string }) {
  const id = useId()
  return (
    <div className={`text-sm ${className}`}>
      <label htmlFor={id} className="font-semibold">{label}</label>
      <input id={id} aria-invalid={error ? true : undefined}
        aria-describedby={error ? `${id}-error` : hint && `${id}-hint`} className={`mt-1 block w-full text-base md:text-sm ${inputStyle}`} {...rest} />
      {error && <p id={`${id}-error`} role="alert" className="mt-1 font-semibold text-alarm">{error}</p>}
      {hint && !error && <p id={`${id}-hint`} className="mt-1 text-muted">{hint}</p>}
    </div>
  )
}
