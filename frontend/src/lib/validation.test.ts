import { expect, test } from 'vitest'
import validation from '../../../shared/validation.json'
import { check, type RuleName } from './validation'

const today = '2026-12-30'
const shift = (days: number) => new Date(Date.parse(today) + days * 86_400_000).toISOString().slice(0, 10)

// The backend runs the same cases in tests/unit/test_validation.py
test.each(validation.cases)('$rule $value$repeat$days is accepted: $ok', ({ rule, value, repeat, days, ok }) => {
  const input = repeat ? String(repeat[0]).repeat(Number(repeat[1])) : days !== undefined ? shift(days) : String(value)
  expect(check(rule as RuleName, input, today) === undefined).toBe(ok)
})
