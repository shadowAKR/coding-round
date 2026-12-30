import { useId, type InputHTMLAttributes } from 'react'

export const inputStyle = 'rounded border border-edge bg-white px-3 py-2 font-normal'

export function Field({ label, hint, className = '', ...rest }:
  InputHTMLAttributes<HTMLInputElement> & { label: string; hint?: string }) {
  const id = useId()
  return (
    <div className={`text-sm ${className}`}>
      <label htmlFor={id} className="font-semibold">{label}</label>
      <input id={id} aria-describedby={hint && `${id}-hint`} className={`mt-1 block w-full text-base md:text-sm ${inputStyle}`} {...rest} />
      {hint && <p id={`${id}-hint`} className="mt-1 text-muted">{hint}</p>}
    </div>
  )
}
