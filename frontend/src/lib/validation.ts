// The API reads the same file, so both sides accept and refuse the same input
import validation from '../../../shared/validation.json'

type TextRule = { min: number; max: number; trim: boolean; pattern?: string; message: string }
export type RuleName = keyof typeof validation.rules | 'minutes' | 'work_date'
export type Problems = Partial<Record<RuleName, string>>

export function check(rule: RuleName, value: string, today = ''): string | undefined {
  if (rule === 'minutes') {
    const { min, max, message } = validation.minutes
    const minutes = Number(value)
    return value.trim() !== '' && Number.isInteger(minutes) && minutes >= min && minutes <= max ? undefined : message
  }
  if (rule === 'work_date') {
    return /^\d{4}-\d{2}-\d{2}$/.test(value) && value <= today ? undefined : validation.work_date.message
  }
  const { min, max, trim, pattern, message } = validation.rules[rule] as TextRule
  const text = trim ? value.trim() : value
  const length = [...text].length // whole characters, as Python counts them
  return length >= min && length <= max && new RegExp(pattern ?? '').test(text) ? undefined : message
}

export function checkAll(values: Partial<Record<RuleName, string>>, today?: string): Problems {
  const problems: Problems = {}
  for (const [rule, value] of Object.entries(values) as [RuleName, string][]) {
    const problem = check(rule, value, today)
    if (problem) problems[rule] = problem
  }
  return problems
}

/** Like the API: a due date must still be to come. */
export const checkDue = (value: string): string | undefined =>
  new Date(value).getTime() > Date.now() ? undefined : validation.due_at.message
