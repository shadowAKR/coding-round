import type { ButtonHTMLAttributes } from 'react'

const looks = {
  primary: 'border-post bg-post text-white hover:border-ink hover:bg-ink',
  quiet: 'border-edge bg-white text-ink hover:border-ink hover:bg-desk',
  link: 'border-transparent text-post underline hover:text-ink',
}

export function Button({ look = 'quiet', className = '', type = 'button', ...rest }:
  ButtonHTMLAttributes<HTMLButtonElement> & { look?: keyof typeof looks }) {
  return (
    <button
      type={type}
      className={`rounded border px-3.5 py-2 text-sm font-semibold transition-colors disabled:cursor-default disabled:opacity-50 ${looks[look]} ${className}`}
      {...rest}
    />
  )
}
