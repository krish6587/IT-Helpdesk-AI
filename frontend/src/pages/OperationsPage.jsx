import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import toast from 'react-hot-toast'
import api from '../api'
import useAuthStore from '../store/authStore'

const statusColors = {
  Operational: 'text-emerald-300',
  Degraded: 'text-amber-300',
  Unavailable: 'text-red-300',
  Maintenance: 'text-blue-300',
  Unknown: 'text-slate-300',
}
const displayDate = (value) => value ? new Date(value).toLocaleString() : '—'
const errorText = (error) => typeof error.response?.data?.detail === 'string'
  ? error.response.data.detail
  : 'The operation could not be completed.'

export default function OperationsPage({ showIncidents = false }) {
  const role = useAuthStore((state) => state.user?.role)
  const staff = ['agent', 'admin'].includes(role)
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [selected, setSelected] = useState(null)
  const [history, setHistory] = useState(null)
  const [description, setDescription] = useState('')
  const [working, setWorking] = useState(false)
  const [revision, setRevision] = useState(0)

  useEffect(() => {
    let active = true
    async function refresh() {
      try {
        const [{ data: summary }, { data: incidents }] = await Promise.all([
          api.get('/operations/services'), api.get('/operations/incidents'),
        ])
        const samples = selected && await api.get(`/operations/services/${selected}/history`)
        if (active) {
          setData({ ...summary, incidents })
          setHistory(samples?.data ?? null)
          setError('')
        }
      } catch (err) {
        if (active) setError(errorText(err))
      }
    }
    refresh()
    const timer = setInterval(refresh, 5000)
    return () => { active = false; clearInterval(timer) }
  }, [selected, revision])

  async function perform(action, success) {
    setWorking(true)
    try {
      await action()
      toast.success(success)
      setRevision((value) => value + 1)
    } catch (err) {
      toast.error(errorText(err))
    } finally {
      setWorking(false)
    }
  }

  const service = data?.services.find((item) => item.id === selected)
  const incident = data?.incidents.find((item) => item.service_id === selected && !item.recovered_at)
  const checks = history?.filter((sample) => sample.healthy != null) ?? []
  const availability = checks.length && Math.round(
    100 * checks.filter((sample) => sample.healthy).length / checks.length,
  )
  const control = 'rounded-md border border-slate-600 px-3 py-2 text-sm hover:bg-slate-800 disabled:opacity-50'

  return (
    <section className="h-full overflow-y-auto bg-slate-950 p-4 text-slate-100 sm:p-8">
      <div className="mx-auto max-w-5xl space-y-6">
        <header>
          <h1 className="text-2xl font-semibold">{showIncidents ? 'Incidents' : 'Service Health'}</h1>
          <p className="mt-1 text-sm text-slate-400">Nexora local demo services</p>
        </header>
        {error && <p role="alert" className="text-red-300">{error}</p>}
        {!data && !error && <p role="status">Loading operational data…</p>}
        {showIncidents && data && (
          <div className="grid gap-3">
            {!data.incidents.length && <p className="text-slate-300">No incidents have been recorded.</p>}
            {data.incidents.map((item) => (
              <article key={item.id} className="rounded-lg border border-slate-700 bg-slate-900 p-4">
                <h2 className="font-semibold">INC-{item.id} · {data.services.find((entry) => entry.id === item.service_id)?.name}</h2>
                <p className="mt-1 text-sm text-slate-300">{item.severity} · {item.recovered_at ? 'Verified recovery' : 'Active'} · {item.affected_employees} employee reports</p>
                <p className="mt-2 text-sm text-slate-300">Opened {displayDate(item.opened_at)} · Check #{item.opening_check_id}</p>
                {item.recovered_at && <p className="text-sm text-emerald-300">Recovered {displayDate(item.recovered_at)} · Check #{item.recovery_check_id}</p>}
                {!item.recovered_at && <Link to="/service-health" className="mt-2 inline-block text-sm text-blue-300">Open Service Health</Link>}
              </article>
            ))}
          </div>
        )}
        {!showIncidents && data && (
          <>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {data.services.map((item) => (
                <button key={item.id} type="button" aria-pressed={selected === item.id}
                  onClick={() => {
                    if (selected !== item.id) { setSelected(item.id); setHistory(null); setDescription('') }
                  }}
                  className="rounded-lg border border-slate-700 bg-slate-900 p-4 text-left hover:border-slate-400 aria-pressed:border-blue-400">
                  <span className="block font-semibold">{item.name}</span>
                  <span className={statusColors[item.status]}>{item.status}</span>
                  <span className="mt-2 block text-xs text-slate-400">Last successful check {displayDate(item.last_success_at)}</span>
                </button>
              ))}
            </div>
            {data.demo_controls && (
              <div className="flex flex-wrap gap-2">
                <button className={control} disabled={working} onClick={() => {
                  if (window.confirm('Simulate an outage in the local attendance service?')) {
                    perform(() => api.put('/operations/demo/attendance', { available: false }), 'Attendance failure enabled. Monitoring will verify the outage.')
                  }
                }}>Simulate attendance outage</button>
                <button className={control} disabled={working}
                  onClick={() => perform(() => api.put('/operations/demo/attendance', { available: true }), 'Attendance restored. Monitoring will verify recovery.')}>Restore attendance</button>
              </div>
            )}
            {service && (
              <article className="space-y-4 rounded-lg border border-slate-700 bg-slate-900 p-4">
                <h2 className="font-semibold">{service.name} check history</h2>
                {checks.length > 0 && (
                  <figure className="space-y-2">
                    <figcaption className="text-sm text-slate-300">
                      {availability}% successful across {checks.length} recent probes
                    </figcaption>
                    <div aria-hidden="true" className="flex gap-0.5">
                      {history.map((sample) => (
                        <span key={sample.id} title={`${displayDate(sample.checked_at)} · ${sample.status}`}
                          className={`h-3 min-w-0 flex-1 rounded-sm ${sample.healthy == null
                            ? 'bg-slate-600' : sample.healthy ? 'bg-emerald-400' : 'bg-red-400'}`} />
                      ))}
                    </div>
                  </figure>
                )}
                {staff && service.last_check_at && (
                  <button className={control} disabled={working}
                    onClick={() => perform(() => api.put(`/operations/services/${selected}/maintenance`, { enabled: !service.maintenance }), 'Maintenance setting updated.')}>
                    {service.maintenance ? 'End maintenance' : 'Start maintenance'}
                  </button>
                )}
                {incident && (
                  <form className="space-y-2" onSubmit={(event) => {
                    event.preventDefault()
                    perform(() => api.post(`/operations/services/${selected}/complaints`, { description }), `Report linked to INC-${incident.id}.`)
                  }}>
                    {incident.reported_by_me ? <p>Your report is linked to INC-{incident.id}.</p> : (
                      <>
                        <label htmlFor="complaint" className="block text-sm">Describe how incident INC-{incident.id} affects you</label>
                        <textarea id="complaint" value={description} onChange={(event) => setDescription(event.target.value)}
                          required minLength={5} maxLength={2000} className="block w-full rounded-md border border-slate-600 bg-slate-950 p-2" />
                        <button className={control} disabled={working || description.trim().length < 5}>Submit report</button>
                      </>
                    )}
                  </form>
                )}
                {history === null && !error && <p role="status">Loading checks…</p>}
                {history?.length === 0 && <p className="text-slate-300">No health checks have been recorded.</p>}
                {!!history?.length && (
                  <div className="max-h-64 overflow-auto">
                    <table className="w-full text-left text-sm">
                      <thead><tr className="text-slate-300"><th scope="col">Time</th><th scope="col">Status</th><th scope="col">Duration</th></tr></thead>
                      <tbody>{[...history].reverse().map((check) => (
                        <tr key={check.id} className="border-t border-slate-800">
                          <td className="py-2">{displayDate(check.checked_at)}</td>
                          <td className={statusColors[check.status]}>{check.status}</td>
                          <td>{check.response_ms == null ? '—' : `${check.response_ms} ms`}</td>
                        </tr>
                      ))}</tbody>
                    </table>
                  </div>
                )}
              </article>
            )}
          </>
        )}
      </div>
    </section>
  )
}
