import type { ButtonHTMLAttributes } from 'react'

const looks = {
  primary: 'bg-teal text-white hover:bg-ink',
  quiet: 'border border-line bg-white hover:border-teal hover:text-teal',
}

export function Button({ look = 'quiet', className = '', type = 'button', ...rest }:
  ButtonHTMLAttributes<HTMLButtonElement> & { look?: keyof typeof looks }) {
  return (
    <button
      type={type}
      className={`rounded-md px-3 py-1.5 text-sm font-medium transition-colors disabled:opacity-50 ${looks[look]} ${className}`}
      {...rest}
    />
  )
}
