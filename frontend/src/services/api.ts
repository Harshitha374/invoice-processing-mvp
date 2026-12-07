
export async function processInvoice(file: File) {
  const formData = new FormData()
  formData.append('file', file)

  const response = await fetch('/api/v1/documents/extract', {
    method: 'POST',
    body: formData,
  })

  const data = await response.json().catch(() => null)

  if (!response.ok) {
    throw new Error(
      data?.detail || data?.message || `Request failed: ${response.status}`
    )
  }

  return data
}
