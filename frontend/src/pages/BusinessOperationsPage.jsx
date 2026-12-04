import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import toast from 'react-hot-toast'
import api from '../api'

const money = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' })
const formatDate = (date) => new Date(date).toLocaleString()
const actionStyle = 'rounded-md border border-slate-600 px-3 py-2 text-sm hover:bg-slate-800 disabled:opacity-50'

export default function BusinessOperationsPage() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [revision, setRevision] = useState(0)
  const [generated, setGenerated] = useState(null)

  useEffect(() => {
    let active = true
    async function refresh() {
      try {
        const response = await api.get('/business/recovery')
        if (active) { setData(response.data); setError('') }
      } catch {
        if (active) setError('Could not load recovery cases.')
      }
    }
    refresh()
    const timer = setInterval(refresh, 5000)
    return () => { active = false; clearInterval(timer) }
  }, [revision])

  async function act(action, message) {
    setBusy(true)
    try {
      await action()
      toast.success(message)
      setRevision((value) => value + 1)
    } catch (failure) {
      const detail = failure.response?.data?.detail
      toast.error(typeof detail === 'string' ? detail : 'The operation could not be completed.')
    } finally {
      setBusy(false)
    }
  }

  const awaiting = generated && !data?.cases.some((record) => record.order_id === generated)
  return (
    <section className="h-full overflow-y-auto bg-slate-950 p-4 text-slate-100 sm:p-8">
      <div className="mx-auto max-w-5xl space-y-6">
        <header>
          <h1 className="text-2xl font-semibold">Business Operations</h1>
          <p className="mt-1 text-sm text-slate-400">Synthetic orders and simulated payments</p>
        </header>
        {error && <p role="alert" className="text-red-300">{error}</p>}
        {!data && !error && <p role="status">Loading recoveries…</p>}
        {data?.demo_enabled && (
          <button className={actionStyle} disabled={busy} onClick={() => act(async () => {
            const { data: result } = await api.post('/business/demo/payment-mismatch', { amount_minor: 149900 })
            setGenerated(result.order_id)
          }, 'Synthetic payment succeeded. The order is pending.')}>Simulate payment-order mismatch</button>
        )}
        {awaiting && <p role="status" className="break-all text-sm text-slate-300">Waiting for reconciliation to check order {generated} after the processing grace period.</p>}
        {data?.cases.length === 0 && <p className="text-slate-300">No payment mismatches have been detected.</p>}
        {data?.cases.map((record) => (
          <article key={record.order_id} className="space-y-3 rounded-lg border border-slate-700 bg-slate-900 p-4">
            <h2 className="break-all font-semibold">Order {record.order_id}</h2>
            <p className="text-sm text-slate-300">At detection, the order was pending and its payment had succeeded for {money.format(record.amount_minor / 100)}.</p>
            <p className="text-sm text-slate-300">Detected {formatDate(record.detected_at)} · Current order {record.order_status} · Payment {record.payment_status}</p>
            {record.verified_at ? (
              <p className="text-sm text-emerald-300">Recovery verified {formatDate(record.verified_at)}</p>
            ) : (
              <button className={actionStyle} disabled={busy} onClick={() => {
                const confirmed = record.approved_at
                  ? window.confirm('Execute approved recovery for this synthetic order?')
                  : window.confirm('Approve confirmation of this synthetic order?')
                if (confirmed) {
                  const stage = record.approved_at ? 'execution' : 'approval'
                  act(() => api.put(`/business/recovery/${record.order_id}/${stage}`),
                    record.approved_at ? 'Recovery verified.' : 'Recovery approved.')
                }
              }}>{record.approved_at ? 'Execute and verify' : 'Approve recovery'}</button>
            )}
            <p className="break-all text-sm text-slate-300">
              Ask the <Link to="/chat" className="text-blue-300 underline">AI Assistant</Link> “Explain recovery {record.order_id}”.
            </p>
          </article>
        ))}
      </div>
    </section>
  )
}
