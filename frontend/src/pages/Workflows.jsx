import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { X } from 'lucide-react'
import toast from 'react-hot-toast'
import api from '../api'
import { Inventory, Code, RequestStats } from './DeskTools'
import useAuthStore from '../store/authStore'

const titles = { people: 'People & Roles', overview: 'Overview', requests: 'Service Requests', onboarding: 'Employee Onboarding & Offboarding',
  assets: 'Assets', approvals: 'Approvals', audit: 'Request Audit', notifications: 'Notifications' }
const field = 'min-w-0 rounded-lg border border-slate-600 bg-slate-950 px-3 py-2 text-sm'
const button = 'rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-500 disabled:opacity-50'
const card = 'rounded-xl border border-slate-700 bg-slate-900 p-5 space-y-3'
const time = value => new Date(value + 'Z').toLocaleString()
const entryKey = e => e.key != null ? 'alert:' + e.key : 'event:' + e.id

function readHidden(key) {
  try {
    return new Set(JSON.parse(localStorage.getItem(key) || '[]'))
  } catch { return new Set() }
}

export default function Workflows({ page }) {
  const [, redraw] = useState(0)
  const user = useAuthStore(s => s.user)
  const [raw, setData] = useState(null)
  const storageKey = 'helpdesk:hidden:' + user.id + (page === 'audit' ? ':audit' : ':notifications')
  const hidden = readHidden(storageKey)
  const visible = e => !hidden.has(entryKey(e))
  const data = raw && (page === 'audit'
    ? { ...raw, timeline: raw.timeline.filter(visible) }
    : { ...raw, alerts: raw.alerts.filter(visible), notifications: raw.notifications.filter(visible) })

  function changeVisibility(entry, remove) {
    const ids = readHidden(storageKey)
    if (remove) ids.add(entryKey(entry))
    else ids.delete(entryKey(entry))
    try {
      localStorage.setItem(storageKey, JSON.stringify([...ids]))
    } catch { toast.error('Unable to save this change in your browser.'); return }
    redraw(n => n + 1)
    if (remove) toast(t => <span>Removed from this browser.
      <button className="ml-3 font-semibold underline" onClick={() => {
        toast.dismiss(t.id)
        changeVisibility(entry, false)
      }}>Undo</button></span>, { duration: 6000 })
  }
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [search, setSearch] = useState('')
  const [joining, setJoining] = useState(true)
  const employees = <select required className={field + ' max-w-full'} name="employee_id" aria-label="Registered employee">
    <option value="">Select registered employee</option>
    {data?.candidates?.map(e => <option key={e.id} value={e.id}>{e.name} - {e.email}</option>)}
  </select>
  const staff = ['admin', 'agent'].includes(user.role)
  const manager = ['admin', 'manager'].includes(user.role)
  const onboarding = page === 'onboarding'

  async function load() {
    try {
      const result = await api.get('/workflows')
      if (page === 'people' || (page === 'assets' && user.role === 'admin')) result.data.people = (await api.get('/workflows/people')).data
      setData(result.data)
      setError('')
    } catch { setError('Unable to load your service desk. Refresh or sign in again.') }
  }
  useEffect(() => {
    setJoining(true)
    setSearch('')
    load()
    const timer = setInterval(load, 15000)
    return () => clearInterval(timer)
  }, [page])

  async function send(path, body, form) {
    setBusy(true)
    try {
      await api.post('/workflows' + path, body)
      if (form?.elements.kind) setJoining(true)
      form?.reset()
      toast.success('Saved')
      await load()
    } catch (e) {
      const detail = e.response?.data?.detail
      toast.error(typeof detail === 'string' ? detail : 'Check the form and try again.')
    } finally { setBusy(false) }
  }

  if (!data) return <p className="p-8 text-slate-200">{error || 'Loading service desk…'}</p>
  const matches = value => value.toLowerCase().includes(search.toLowerCase())
  const requests = data.requests.filter(r => {
    if (page === 'approvals' && r.status !== 'Pending') return false
    if (onboarding !== r.kind.startsWith('Employee ')) return false
    return matches([r.kind, r.reason, r.status, r.id, data.names[r.employee]].join(' '))
  })
  const events = page === 'audit' ? data.timeline : [...data.alerts, ...data.notifications].sort((a,b) => b.created.localeCompare(a.created))
  const metrics = [
    ['Active requests', data.requests.filter(r => r.active_key).length, 'requests'],
    ['Pending approval', data.requests.filter(r => r.status === 'Pending').length, manager ? 'approvals' : 'requests'],
    [staff ? 'Inventory' : 'My assets', data.assets.length, 'assets'],
    ['Unread updates', [...data.alerts, ...data.notifications].filter(n => !n.seen).length, 'notifications'],
  ]
  const assets = data.assets.filter(a => matches([a.serial, a.kind, a.model, a.condition].join(' ')))

  return <section className="h-full overflow-auto bg-slate-950 text-slate-100 p-4 sm:p-8">
    <div className="max-w-5xl mx-auto space-y-5">
      <header><p className="text-sm text-slate-400">{data.department} / {user.name}</p>
        <h1 className="text-2xl font-semibold mt-2">{titles[page]}</h1></header>
      {error && <p role="alert">{error}</p>}
      {page === 'requests' && user.role === 'admin' && <RequestStats rows={data.requests.filter(r => !r.kind.startsWith('Employee '))} search={setSearch} />}
      {page === 'people' && data.people?.map(person =>
        <form key={person.id} className={card} onSubmit={async e => {
          e.preventDefault()
          if (!window.confirm('Update permissions for ' + person.email + '?')) return
          try {
            await api.put('/workflows/people/' + person.id, Object.fromEntries(new FormData(e.currentTarget)))
            toast.success('Employee updated')
            load()
          } catch { toast.error('Unable to update employee') }
        }}>
          <h2>{person.name} · {person.email}</h2>
          <Code person={person} />
          <div className="flex flex-wrap gap-3">
            <select name="role" aria-label="Role" className={field} defaultValue={person.role}>
              {['user','manager','agent','admin'].map(role => <option key={role}>{role}</option>)}
            </select>
            <select name="department" aria-label="Department" className={field} required defaultValue={person.department || ''}>
              <option value="">Select department</option>
              {['Engineering','Human Resources','Finance','Sales','Operations','IT Support'].map(d => <option key={d}>{d}</option>)}
            </select>
            <button disabled={user.id === person.id} className={button}>Save access</button>
          </div>
        </form>)}
      {page === 'overview' && <>
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">{metrics.map(([label, value, path]) =>
          <Link key={label} to={'/' + path} className={card}><p className="text-slate-300 text-sm">{label}</p>
            <p className="text-3xl font-semibold">{value}</p></Link>)}</div>
        {user.role === 'admin' && <section className={card}>
          <h2 className="font-semibold">SLA targets in minutes</h2>
          {Object.entries(data.policies).map(([priority, values]) =>
            <form key={priority} className="flex gap-3 flex-wrap items-center" onSubmit={e => {
              e.preventDefault()
              send('/policy', {priority, ...Object.fromEntries(new FormData(e.currentTarget))})
            }}>
              <span className="w-24">{priority}</span>
              <label>Response <input className={field + ' w-24'} name="response" type="number" min="1" defaultValue={values[0]} required /></label>
              <label>Resolution <input className={field + ' w-24'} name="resolution" type="number" min="1" defaultValue={values[1]} required /></label>
              <button className={button} disabled={busy}>Save</button>
            </form>)}
        </section>}
        <h2 className="font-semibold">Latest updates</h2>
        {data.notifications.slice(0, 5).map(e => <p key={e.id} className={card}>{e.message}</p>)}
        {!data.notifications.length && <p>No updates yet.</p>}
      </>}
      {['requests','approvals','onboarding','assets'].includes(page) &&
        <input className={field + ' w-full'} aria-label="Search" placeholder="Search records…" value={search} onChange={e => setSearch(e.target.value)} />}
      {((page === 'requests' && user.role !== 'admin') || (onboarding && manager)) &&
        <form key={page} className={card} onSubmit={e => {
          e.preventDefault()
          send('', Object.fromEntries(new FormData(e.currentTarget)), e.currentTarget)
        }}>
          <div className="flex flex-wrap gap-3">
            <select onChange={e => setJoining(e.target.value === "Employee onboarding")} aria-label="Request type" className={field} name="kind">
              {data.catalog.filter(k => k.startsWith('Employee ') === onboarding).map(k => <option key={k}>{k}</option>)}
            </select>
            <select className={field} name="priority" aria-label="Priority" defaultValue="P3">
              {['P1','P2','P3','P4'].map(p => <option key={p}>{p}</option>)}
            </select>
            {onboarding && joining && employees}
            {onboarding && <label>Joining or exit date <input className={field} type="date" name="due" required /></label>}
          </div>
          <textarea required minLength={5} maxLength={1000} className={field + ' w-full'} name="reason"
            placeholder={onboarding ? 'Employee name, designation and requirements' : 'Business justification'} />
          <button disabled={busy} className={button}>Submit request</button>
        </form>}
      {['requests','onboarding','approvals'].includes(page) && <>
        {!requests.length && <p>No matching requests.</p>}
        {requests.map(r => {
          const tasks = data.tasks.filter(t => t.request_id === r.id)
          const next = tasks.find(t => !t.evidence)
          const eligible = data.assets.filter(a => ['Equipment return','Hardware maintenance'].includes(r.kind)
            ? a.owner === r.employee : !a.owner && a.condition === 'Good' && a.kind === (r.kind.startsWith('Laptop') ? 'Laptop' : 'Software licence'))
          const canApprove = manager && r.status === 'Pending' && user.id !== r.employee
          const canComplete = staff && r.status === 'Approved'
          const canTask = next && (user.role === 'admin' || (next.team === 'Manager' ? manager : staff))
          return <article key={r.id} className={card}>
            <div className="flex flex-wrap justify-between gap-2"><h2 className="font-semibold">{r.kind} · {onboarding && "Requested by "}{data.names[r.employee]}</h2>
              <span className="text-blue-300">{r.status}</span></div>
            <p className="break-words">{r.reason}</p>
            <p className="text-xs text-slate-400 break-all">{r.id} · {r.priority} · Due {r.due} · {r.department}</p>
            {r.kind === 'Employee onboarding' && (data.linked?.[r.id]
              ? <p>Employee: {data.linked[r.id]}</p>
              : manager && r.status === 'In progress' && <form className="flex flex-wrap gap-2" onSubmit={e => {
                e.preventDefault()
                const select = e.currentTarget.elements.employee_id
                if (window.confirm('Link ' + select.selectedOptions[0].text + ' and verify assigned assets? This link is permanent.'))
                  send('/' + r.id + '/employee', { employee_id: select.value })
              }}>{employees}<button className={button} disabled={busy}>Link employee</button></form>)}
            {user.role === 'admin' && <details className="text-sm text-slate-400">
              <summary className="cursor-pointer text-blue-300">Email preview</summary>
              <p className="mt-2">Subject: Service request update</p>
              <p>Your service request status is {r.status}. Sign in to the helpdesk for details.</p>
              <p className="mt-2 text-xs">Preview only. Delivery requires a configured mail server and an approved recipient.</p>
            </details>}
            {!!tasks.length && <div><p>{Math.round(tasks.filter(t => t.evidence).length * 100 / tasks.length)}% completed</p>
              {tasks.map(t => <p className="text-sm py-1" key={t.id}>{t.evidence ? '✓' : '○'} {t.title} · {t.team} {t.evidence}</p>)}</div>}
            <details><summary className="cursor-pointer text-sm text-blue-300">Activity history</summary>
              {data.timeline.filter(e => e.request_id === r.id).map(e => <p className="text-sm py-1" key={e.id}>{time(e.created)} · {e.message}</p>)}</details>
            <form className="flex flex-wrap gap-2" onSubmit={e => {
              e.preventDefault()
              const action = e.nativeEvent.submitter.value
              if (action !== 'comment' && !window.confirm('Confirm ' + action + ' for ' + r.kind + '?')) return
              send('/' + r.id, { ...Object.fromEntries(new FormData(e.currentTarget)), action, task_id: next?.id }, e.currentTarget)
            }}>
              <input className={field + ' flex-1'} name="note" placeholder="Comment, reason or evidence" />
              {canComplete && ['Laptop allocation','Laptop replacement','Software licence','Equipment return','Hardware maintenance'].includes(r.kind) &&
                <select className={field} name="serial"><option value="">Select asset</option>
                  {eligible.map(a => <option key={a.serial} value={a.serial}>{a.serial} · {a.model}</option>)}</select>}
              <button className={field} disabled={busy} value="comment">Comment</button>
              {canApprove && <><button disabled={busy} className={button} value="approve">Approve</button>
                <button disabled={busy} className={field} value="reject">Reject</button></>}
              {canComplete && <button disabled={busy} className={button} value="complete">Complete</button>}
              {canTask && <button disabled={busy} className={button} value="task">Finish {next.title}</button>}
            </form>
          </article>
        })}
      </>}
      {page === 'assets' && user.role === 'admin' && <Inventory assets={assets} people={data.people || []} reload={load} />}
      {page === 'assets' && user.role !== 'admin' && <>
        <p>{assets.length} assets · {assets.filter(a => a.owner).length} assigned</p>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">{assets.map(a => <article key={a.serial} className={card}>
          <h2>{a.kind} · {a.serial}</h2><p>{a.model}</p><p className="text-sm text-slate-300">{a.owner ? 'Assigned' : a.condition === 'Good' ? 'Available' : a.condition} · Expiry {a.expiry}</p>
        </article>)}</div>
      </>}
      {['audit','notifications'].includes(page) && <>
        {page === 'notifications' && <button disabled={busy} className={button} onClick={() => send('/read', {})}>Mark all read</button>}
        {!events.length && <p>No updates yet.</p>}
        {events.map(e => <article key={entryKey(e)} className={card}>
          <div className="flex items-start justify-between gap-3">
            <p className="min-w-0 break-words">{e.message}</p>
            <button type="button" title="Remove from this list on this browser"
              aria-label={'Remove ' + e.message}
              className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-slate-600 px-2 py-1 text-xs text-slate-300 hover:border-rose-400 hover:text-rose-300"
              onClick={() => changeVisibility(e, true)}><X size={14} aria-hidden="true" />Remove</button>
          </div>
          <p className="text-xs text-slate-400 break-all">{time(e.created)} · {e.request_id} {page === 'audit' && ' · Actor ' + e.actor}</p></article>)}
      </>}
    </div>
  </section>
}

