
import { useRef, useState } from 'react'
import { Upload, FileText, X, LoaderCircle } from 'lucide-react'

interface FileUploadProps {
  onProcess: (file: File) => Promise<void>
  loading: boolean
}

export default function FileUpload({
  onProcess,
  loading,
}: FileUploadProps) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [error, setError] = useState('')

  function selectFile(file?: File) {
    setError('')

    if (!file) return

    const allowedTypes = [
      'application/pdf',
      'image/png',
      'image/jpeg',
      'image/jpg',
    ]

    if (!allowedTypes.includes(file.type)) {
      setError('Please select a PDF, PNG or JPG file.')
      return
    }

    if (file.size > 15 * 1024 * 1024) {
      setError('File size must be less than 15 MB.')
      return
    }

    setSelectedFile(file)
  }

  async function handleProcess() {
    if (!selectedFile) return

    try {
      setError('')
      await onProcess(selectedFile)
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Unable to process invoice.'
      )
    }
  }

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-6 md:p-8">
      <div className="mb-6">
        <h3 className="text-lg font-semibold">Process a new invoice</h3>
        <p className="mt-1 text-sm text-slate-500">
          Upload a supplier invoice to extract information and run
          verification checks.
        </p>
      </div>

      <input
        ref={inputRef}
        type="file"
        accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg"
        className="hidden"
        onChange={(event) => selectFile(event.target.files?.[0])}
      />

      {!selectedFile ? (
        <button
          type="button"
          onClick={() => inputRef.current?.click()}
          className="flex w-full flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 px-5 py-12 text-center transition hover:border-blue-400 hover:bg-blue-50/40"
        >
          <div className="mb-4 rounded-full bg-blue-100 p-4 text-blue-700">
            <Upload size={28} />
          </div>
          <span className="font-semibold">Choose an invoice</span>
          <span className="mt-2 text-sm text-slate-500">
            PDF, PNG or JPG
          </span>
          <span className="mt-1 text-xs text-slate-400">
            Maximum 15 MB
          </span>
        </button>
      ) : (
        <div className="flex items-center justify-between gap-3 rounded-xl border border-blue-200 bg-blue-50/50 p-4">
          <div className="flex min-w-0 items-center gap-3">
            <FileText className="shrink-0 text-blue-600" size={25} />
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold">
                {selectedFile.name}
              </p>
              <p className="text-xs text-slate-500">
                {(selectedFile.size / (1024 * 1024)).toFixed(2)} MB
              </p>
            </div>
          </div>

          <button
            type="button"
            disabled={loading}
            onClick={() => {
              setSelectedFile(null)
              setError('')
              if (inputRef.current) inputRef.current.value = ''
            }}
            className="rounded-lg p-2 text-slate-500 hover:bg-white"
            aria-label="Remove selected file"
          >
            <X size={18} />
          </button>
        </div>
      )}

      {error && (
        <p className="mt-3 rounded-lg bg-red-50 p-3 text-sm text-red-700">
          {error}
        </p>
      )}

      {selectedFile && (
        <button
          type="button"
          onClick={handleProcess}
          disabled={loading}
          className="mt-4 flex w-full items-center justify-center gap-2 rounded-lg bg-blue-600 px-5 py-3 text-sm font-semibold text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {loading ? (
            <>
              <LoaderCircle className="animate-spin" size={18} />
              Processing invoice...
            </>
          ) : (
            <>
              <Upload size={18} />
              Process invoice
            </>
          )}
        </button>
      )}
    </section>
  )
}
