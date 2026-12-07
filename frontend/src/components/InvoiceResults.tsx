
import {
  AlertTriangle,
  CheckCircle2,
  XCircle,
  Clock,
  FileText,
  ShieldCheck,
} from 'lucide-react'

interface InvoiceResultsProps {
  data: any
}

const money = (currency: string, value: string | number | null) => {
  if (value === null || value === undefined) return '—'
  return `${currency || ''}${value}`
}

function StatusBadge({ status }: { status: string | null }) {
  const styles: Record<string, string> = {
    PASS: 'bg-emerald-50 text-emerald-700',
    FAIL: 'bg-red-50 text-red-700',
    ERROR: 'bg-orange-50 text-orange-700',
    HIGH: 'bg-red-50 text-red-700',
    MEDIUM: 'bg-amber-50 text-amber-700',
    HOLD: 'bg-orange-50 text-orange-700',
    LOW: 'bg-emerald-50 text-emerald-700',
  }

  const Icon =
    status === 'PASS' ? CheckCircle2 :
    status === 'FAIL' || status === 'ERROR' ? XCircle :
    AlertTriangle

  return (
    <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-semibold ${styles[status || ''] || 'bg-slate-100 text-slate-600'}`}>
      <Icon size={13} />
      {status || 'N/A'}
    </span>
  )
}

export default function InvoiceResults({ data }: InvoiceResultsProps) {
  if (!data) return null

  const invoice = data.invoice_extraction || {}
  const reconciliation = data.reconciliation || {}
  const verification = data.verification || {}
  const decision = data.final_decision || {}
  const summary = decision.summary || {}

  const checkGroups = [
    { name: 'Mandatory fields', key: 'mandatory_fields' },
    { name: 'Arithmetic checks', key: 'arithmetic' },
    { name: 'Date validation', key: 'dates' },
    { name: 'Duplicate detection', key: 'duplicate' },
    { name: 'Extraction reliability', key: 'extraction_reliability' },
    { name: 'Purchase order verification', key: 'purchase_order' },
    { name: 'Tax exemption verification', key: 'tax_exemption' },
  ]

  const riskStyles: Record<string, string> = {
    LOW: 'border-emerald-200 bg-emerald-50 text-emerald-800',
    MEDIUM: 'border-amber-200 bg-amber-50 text-amber-800',
    HIGH: 'border-red-200 bg-red-50 text-red-800',
    HOLD: 'border-orange-200 bg-orange-50 text-orange-800',
  }

  const risk = decision.risk_level || 'HOLD'

  return (
    <div className="space-y-6">

      {/* Final decision */}
      <section className={`rounded-xl border p-6 ${riskStyles[risk] || riskStyles.HOLD}`}>
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <p className="text-xs font-bold uppercase tracking-wider">
              Final risk assessment
            </p>
            <h2 className="mt-2 text-3xl font-bold">{risk} RISK</h2>
            <p className="mt-1 text-sm font-medium">
              {decision.decision?.replaceAll('_', ' ') || 'Decision unavailable'}
            </p>
          </div>

          <div className="rounded-lg bg-white/70 p-4">
            <ShieldCheck size={28} />
            <p className="mt-2 text-sm font-semibold">
              {decision.verification_status || 'UNKNOWN'}
            </p>
            <p className="text-xs">Verification status</p>
          </div>
        </div>

        {decision.verification_incomplete && (
          <p className="mt-4 text-sm font-medium">
            Some checks could not be completed. Do not automatically approve.
          </p>
        )}
      </section>

      {/* Verification summary */}
      <section className="rounded-xl border border-slate-200 bg-white p-6">
        <h3 className="mb-4 font-semibold">Verification summary</h3>

        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          {[
            { label: 'Total findings', value: summary.total_findings ?? 0, color: 'text-slate-800' },
            { label: 'Passed', value: summary.passed ?? 0, color: 'text-emerald-700' },
            { label: 'Failed', value: summary.failed ?? 0, color: 'text-red-700' },
            { label: 'Errors', value: summary.errors ?? 0, color: 'text-orange-700' },
          ].map((item) => (
            <div key={item.label} className="rounded-lg bg-slate-50 p-4">
              <p className="text-xs text-slate-500">{item.label}</p>
              <p className={`mt-2 text-2xl font-bold ${item.color}`}>
                {item.value}
              </p>
            </div>
          ))}
        </div>
      </section>

      {/* Invoice details */}
      <section className="rounded-xl border border-slate-200 bg-white p-6">
        <div className="mb-5 flex items-center gap-2">
          <FileText className="text-blue-600" size={20} />
          <h3 className="font-semibold">Extracted invoice details</h3>
        </div>

        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {[
            ['Vendor', invoice.vendor_name],
            ['Invoice number', invoice.invoice_number],
            ['Invoice date', invoice.invoice_date_raw],
            ['Due date', invoice.due_date_raw],
            ['Bill to', invoice.bill_to_name],
            ['Currency', invoice.currency],
            ['Invoice PO', invoice.invoice_po_reference],
            ['Buyer PO', invoice.buyer_po_reference],
            ['Vendor tax ID', invoice.vendor_tax_id],
          ].map(([label, value]) => (
            <div key={label}>
              <p className="text-xs text-slate-500">{label}</p>
              <p className="mt-1 break-words text-sm font-medium">
                {value ?? 'Not available'}
              </p>
            </div>
          ))}
        </div>

        <div className="mt-6 border-t border-slate-100 pt-5">
          <h4 className="mb-3 text-sm font-semibold">Line items</h4>

          <div className="overflow-x-auto">
            <table className="w-full min-w-[500px] text-left text-sm">
              <thead className="bg-slate-50 text-xs text-slate-500">
                <tr>
                  <th className="p-3">Description</th>
                  <th className="p-3">Quantity</th>
                  <th className="p-3">Unit price</th>
                  <th className="p-3">Total</th>
                </tr>
              </thead>
              <tbody>
                {(invoice.line_items || []).map((item: any, index: number) => (
                  <tr key={index} className="border-b border-slate-100">
                    <td className="p-3 font-medium">{item.description}</td>
                    <td className="p-3">{item.quantity}</td>
                    <td className="p-3">{money(invoice.currency, item.unit_price)}</td>
                    <td className="p-3">{money(invoice.currency, item.line_total)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="ml-auto mt-5 max-w-xs space-y-2 text-sm">
            <div className="flex justify-between">
              <span className="text-slate-500">Subtotal</span>
              <span>{money(invoice.currency, invoice.subtotal)}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-slate-500">Tax</span>
              <span>{money(invoice.currency, invoice.tax_amount)}</span>
            </div>
            <div className="flex justify-between border-t border-slate-200 pt-3 font-bold">
              <span>Grand total</span>
              <span>{money(invoice.currency, invoice.grand_total)}</span>
            </div>
          </div>
        </div>
      </section>

      {/* Verification checks */}
      <section className="rounded-xl border border-slate-200 bg-white p-6">
        <div className="mb-5 flex items-center gap-2">
          <ShieldCheck className="text-blue-600" size={20} />
          <h3 className="font-semibold">Verification checks</h3>
        </div>

        <div className="space-y-4">
          {checkGroups.map((group) => {
            const findings = verification[group.key] || []

            const hasFailure = findings.some(
              (item: any) => item.result === 'FAIL' || item.result === 'ERROR'
            )

            const hasHold = findings.some(
              (item: any) => item.severity === 'HOLD'
            )

            const status = hasFailure
              ? 'FAIL'
              : hasHold
                ? 'HOLD'
                : 'PASS'

            return (
              <div key={group.key} className="rounded-lg border border-slate-200 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h4 className="text-sm font-semibold">{group.name}</h4>
                  <StatusBadge status={status} />
                </div>

                {findings.length === 0 ? (
                  <p className="mt-2 text-xs text-slate-500">
                    No findings reported for this check.
                  </p>
                ) : (
                  <div className="mt-3 space-y-3">
                    {findings.map((finding: any, index: number) => (
                      <div key={`${finding.rule_code}-${index}`} className="border-t border-slate-100 pt-3">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-xs font-semibold">
                            {finding.rule_code?.replaceAll('_', ' ')}
                          </span>
                          <StatusBadge status={finding.result} />
                          {finding.severity && (
                            <StatusBadge status={finding.severity} />
                          )}
                        </div>

                        <p className="mt-2 text-sm text-slate-600">
                          {finding.explanation}
                        </p>

                        {(finding.expected || finding.actual) && (
                          <div className="mt-2 grid gap-2 text-xs sm:grid-cols-2">
                            {finding.expected && (
                              <p className="rounded bg-slate-50 p-2">
                                <strong>Expected:</strong> {finding.expected}
                              </p>
                            )}
                            {finding.actual && (
                              <p className="rounded bg-slate-50 p-2">
                                <strong>Actual:</strong> {finding.actual}
                              </p>
                            )}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )
          })}
        </div>
      </section>

      {/* Reconciliation */}
      <section className="rounded-xl border border-slate-200 bg-white p-6">
        <h3 className="mb-4 font-semibold">Extraction reconciliation</h3>

        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          {[
            ['Total fields', reconciliation.summary?.total_fields],
            ['OCR supported', reconciliation.summary?.ocr_supported_fields],
            ['AI only', reconciliation.summary?.ai_only_fields],
            ['Unavailable', reconciliation.summary?.unavailable_fields],
          ].map(([label, value]) => (
            <div key={String(label)} className="rounded-lg bg-slate-50 p-3">
              <p className="text-xs text-slate-500">{label}</p>
              <p className="mt-1 text-xl font-bold">{value ?? '—'}</p>
            </div>
          ))}
        </div>

        <p className="mt-4 text-sm text-slate-600">
          Recommendation:{' '}
          <strong>
            {reconciliation.review_recommendation?.status?.replaceAll('_', ' ') || 'Unavailable'}
          </strong>
        </p>
      </section>

      <p className="flex items-center gap-2 text-xs text-slate-400">
        <Clock size={14} />
        Processed file: {data.filename || 'Unknown'}
      </p>
    </div>
  )
}
