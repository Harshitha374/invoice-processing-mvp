
import { useState, useEffect, useCallback } from 'react'
import {
  LayoutDashboard,
  FileText,
  Upload,
  History,
  Settings,
  ShieldCheck,
  Menu,
  RefreshCw,
} from 'lucide-react'

import FileUpload from './components/FileUpload'
import InvoiceResults from './components/InvoiceResults'
import { processInvoice } from './services/api'

interface InvoiceHistoryItem {
  id: number
  invoice_number: string | null
  vendor_name: string | null
}

function App() {
  const [activeTab, setActiveTab] = useState('Dashboard')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<any>(null)
  const [apiError, setApiError] = useState('')

  const [invoices, setInvoices] = useState<InvoiceHistoryItem[]>([])
  const [historyLoading, setHistoryLoading] = useState(false)
  const [historyError, setHistoryError] = useState('')

  const navigation = [
    { name: 'Dashboard', icon: LayoutDashboard },
    { name: 'Process Invoice', icon: Upload },
    { name: 'Invoice History', icon: History },
  ]

  const fetchInvoiceHistory = useCallback(async () => {
    setHistoryLoading(true)
    setHistoryError('')

    try {
      const response = await fetch('/api/v1/invoices')

      const data = await response.json().catch(() => null)

      if (!response.ok) {
        throw new Error(
          data?.detail || 'Unable to load invoice history.'
        )
      }

      setInvoices(data?.invoices || [])
    } catch (error) {
      setHistoryError(
        error instanceof Error
          ? error.message
          : 'Something went wrong while loading history.'
      )
    } finally {
      setHistoryLoading(false)
    }
  }, [])

  useEffect(() => {
    if (activeTab === 'Invoice History') {
      fetchInvoiceHistory()
    }
  }, [activeTab, fetchInvoiceHistory])

  async function handleProcess(file: File) {
    setLoading(true)
    setResult(null)
    setApiError('')

    try {
      const response = await processInvoice(file)
      setResult(response)

      // Refresh history after successful processing.
      await fetchInvoiceHistory()
    } catch (error) {
      setApiError(
        error instanceof Error
          ? error.message
          : 'Something went wrong.'
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-800">
      <div className="flex min-h-screen">

        {/* Sidebar */}
        <aside className="hidden w-64 shrink-0 border-r border-slate-200 bg-white md:flex md:flex-col">
          <div className="flex h-20 items-center gap-3 border-b border-slate-100 px-6">
            <div className="rounded-xl bg-blue-600 p-2 text-white">
              <ShieldCheck size={23} />
            </div>

            <div>
              <h1 className="text-xl font-bold">SmartDocs</h1>
              <p className="text-xs text-slate-500">
                Invoice Intelligence
              </p>
            </div>
          </div>

          <nav className="flex-1 space-y-2 p-4">
            <p className="mb-4 px-3 text-xs font-semibold uppercase tracking-wider text-slate-400">
              Workspace
            </p>

            {navigation.map((item) => {
              const Icon = item.icon
              const active = activeTab === item.name

              return (
                <button
                  key={item.name}
                  onClick={() => setActiveTab(item.name)}
                  className={`flex w-full items-center gap-3 rounded-lg px-3 py-3 text-sm font-medium transition ${
                    active
                      ? 'bg-blue-50 text-blue-700'
                      : 'text-slate-600 hover:bg-slate-50'
                  }`}
                >
                  <Icon size={19} />
                  {item.name}
                </button>
              )
            })}
          </nav>

          <div className="border-t border-slate-100 p-4">
            <div className="flex items-center gap-3 rounded-lg bg-slate-50 p-3">
              <Settings size={19} className="text-slate-500" />
              <div>
                <p className="text-sm font-medium">SmartDocs MVP</p>
                <p className="text-xs text-slate-500">
                  Document processing
                </p>
              </div>
            </div>
          </div>
        </aside>

        {/* Main content */}
        <main className="min-w-0 flex-1">
          <header className="flex h-20 items-center justify-between border-b border-slate-200 bg-white px-5 md:px-8">
            <div className="flex items-center gap-3">
              <button
                onClick={() => setActiveTab('Dashboard')}
                className="text-slate-500 md:hidden"
              >
                <Menu size={22} />
              </button>

              <div>
                <h2 className="text-lg font-semibold">{activeTab}</h2>
                <p className="text-xs text-slate-500">
                  Manage and review supplier invoices
                </p>
              </div>
            </div>

            <div className="flex items-center gap-2 rounded-full bg-emerald-50 px-3 py-2 text-xs font-medium text-emerald-700">
              <span className="h-2 w-2 rounded-full bg-emerald-500" />
              Workspace active
            </div>
          </header>

          <div className="mx-auto max-w-6xl space-y-6 p-5 md:p-8">

            {/* Dashboard */}
            {activeTab === 'Dashboard' && (
              <>
                <section>
                  <h2 className="text-2xl font-bold tracking-tight">
                    Welcome to SmartDocs
                  </h2>
                  <p className="mt-2 text-sm text-slate-500">
                    Extract, verify and review supplier invoices with
                    AI-powered document processing.
                  </p>
                </section>

                <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                  <div className="rounded-xl border border-slate-200 bg-white p-5">
                    <div className="flex items-center justify-between">
                      <p className="text-sm text-slate-500">
                        Invoice processing
                      </p>
                      <FileText className="text-blue-600" size={21} />
                    </div>
                    <p className="mt-3 text-2xl font-bold">Ready</p>
                    <p className="mt-1 text-xs text-slate-400">
                      Upload an invoice to begin
                    </p>
                  </div>

                  <div className="rounded-xl border border-slate-200 bg-white p-5">
                    <div className="flex items-center justify-between">
                      <p className="text-sm text-slate-500">
                        Verification engine
                      </p>
                      <ShieldCheck className="text-emerald-600" size={21} />
                    </div>
                    <p className="mt-3 text-2xl font-bold">7 Checks</p>
                    <p className="mt-1 text-xs text-slate-400">
                      Automated invoice verification
                    </p>
                  </div>

                  <div className="rounded-xl border border-slate-200 bg-white p-5">
                    <div className="flex items-center justify-between">
                      <p className="text-sm text-slate-500">
                        Review workflow
                      </p>
                      <History className="text-amber-600" size={21} />
                    </div>
                    <p className="mt-3 text-2xl font-bold">Enabled</p>
                    <p className="mt-1 text-xs text-slate-400">
                      Human review for flagged invoices
                    </p>
                  </div>
                </section>

                <section className="rounded-xl border border-slate-200 bg-white p-6">
                  <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
                    <div>
                      <h3 className="font-semibold">Recent invoices</h3>
                      <p className="mt-1 text-sm text-slate-500">
                        Recently processed supplier invoices
                      </p>
                    </div>

                    <button
                      onClick={() => setActiveTab('Invoice History')}
                      className="text-sm font-semibold text-blue-600 hover:text-blue-700"
                    >
                      View all invoices
                    </button>
                  </div>

                  <div className="mt-4 overflow-x-auto">
                    <table className="w-full text-left text-sm">
                      <thead>
                        <tr className="border-b border-slate-200 text-xs text-slate-500">
                          <th className="px-3 py-3 font-medium">
                            Invoice Number
                          </th>
                          <th className="px-3 py-3 font-medium">
                            Vendor Name
                          </th>
                        </tr>
                      </thead>

                      <tbody>
                        {invoices.slice(0, 5).map((invoice) => (
                          <tr
                            key={invoice.id}
                            className="border-b border-slate-100 last:border-0"
                          >
                            <td className="px-3 py-4 font-medium">
                              {invoice.invoice_number || 'Not available'}
                            </td>
                            <td className="px-3 py-4 text-slate-600">
                              {invoice.vendor_name || 'Not available'}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>

                    {invoices.length === 0 && (
                      <p className="py-6 text-center text-sm text-slate-400">
                        No processed invoices yet.
                      </p>
                    )}
                  </div>
                </section>
              </>
            )}

            {/* Process Invoice */}
            {activeTab === 'Process Invoice' && (
              <>
                <section>
                  <h2 className="text-2xl font-bold tracking-tight">
                    Process a new invoice
                  </h2>
                  <p className="mt-2 text-sm text-slate-500">
                    Upload a supplier invoice to extract its details
                    and run verification checks.
                  </p>
                </section>

                <FileUpload
                  onProcess={handleProcess}
                  loading={loading}
                />

                {apiError && (
                  <div className="rounded-xl border border-red-200 bg-red-50 p-5">
                    <h3 className="font-semibold text-red-800">
                      Invoice processing failed
                    </h3>
                    <p className="mt-2 text-sm text-red-700">
                      {apiError}
                    </p>
                  </div>
                )}

                {result !== null && (
                  <InvoiceResults data={result} />
                )}
              </>
            )}

            {/* Invoice History */}
            {activeTab === 'Invoice History' && (
              <section className="rounded-xl border border-slate-200 bg-white p-6">
                <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
                  <div>
                    <h2 className="text-xl font-bold">
                      Invoice History
                    </h2>
                    <p className="mt-1 text-sm text-slate-500">
                      Previously processed supplier invoices
                    </p>
                  </div>

                  <button
                    onClick={fetchInvoiceHistory}
                    disabled={historyLoading}
                    className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-200 px-4 py-2 text-sm font-medium hover:bg-slate-50 disabled:opacity-50"
                  >
                    <RefreshCw
                      size={15}
                      className={historyLoading ? 'animate-spin' : ''}
                    />
                    Refresh
                  </button>
                </div>

                {historyError && (
                  <div className="mt-5 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
                    {historyError}
                  </div>
                )}

                <div className="mt-6 overflow-x-auto">
                  <table className="w-full min-w-[450px] text-left text-sm">
                    <thead>
                      <tr className="border-b border-slate-200 bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                        <th className="px-4 py-4 font-semibold">
                          Invoice Number
                        </th>
                        <th className="px-4 py-4 font-semibold">
                          Vendor Name
                        </th>
                      </tr>
                    </thead>

                    <tbody>
                      {invoices.map((invoice) => (
                        <tr
                          key={invoice.id}
                          className="border-b border-slate-100 last:border-0 hover:bg-slate-50"
                        >
                          <td className="px-4 py-4 font-medium text-slate-800">
                            {invoice.invoice_number || 'Not available'}
                          </td>

                          <td className="px-4 py-4 text-slate-600">
                            {invoice.vendor_name || 'Not available'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>

                  {historyLoading && (
                    <p className="py-8 text-center text-sm text-slate-500">
                      Loading invoice history...
                    </p>
                  )}

                  {!historyLoading &&
                    !historyError &&
                    invoices.length === 0 && (
                      <p className="py-10 text-center text-sm text-slate-400">
                        No invoices have been processed yet.
                      </p>
                    )}
                </div>

                <p className="mt-4 text-xs text-slate-400">
                  Total invoices: {invoices.length}
                </p>
              </section>
            )}

          </div>
        </main>
      </div>
    </div>
  )
}

export default App
