export class ApiError extends Error {
  status: number
  /** What is wrong with each form field, as the API sees it */
  fields: Record<string, string>
  constructor(status: number, message: string, fields: Record<string, string> = {}) {
    super(message)
    this.status = status
    this.fields = fields
  }
}

export async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  let response: Response
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiError(0, 'No connection to the server. Please try again.')
  }
  if (response.status === 204) return undefined as T
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    const problems: { field: string; message: string }[] = data?.errors ?? []
    throw new ApiError(
      response.status,
      data?.detail ?? 'Something went wrong. Please try again.',
      Object.fromEntries(problems.map(({ field, message }) => [field, message])),
    )
  }
  return data as T
}
