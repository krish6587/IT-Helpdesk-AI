import { useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import api from '../api'

const card = 'rounded-xl border border-slate-700 bg-slate-900 p-4 space-y-3'
const btn = 'rounded-lg bg-blue-600 hover:bg-blue-500 px-3 py-2 text-sm text-white disabled:opacity-50'
const field = 'block mt-1 w-full rounded-lg border border-slate-600 bg-slate-950 p-2 text-slate-100'
const values = e => Object.fromEntries(new FormData(e.currentTarget))
function fail(err) {
  const detail = err.response?.data?.detail
  toast.error(typeof detail === 'string' ? detail : 'Check your entries and try again.')
}

export function Code({ person }) {
  const [code, setCode] = useState('')
  if (person.role === 'admin') return null
  return <div className="text-sm">
    <button type="button" className="text-blue-300" onClick={async () => {
      if (code) return setCode('')
      if (!confirm('Have you verified the identity of ' + person.email + '? Only share this code privately with that person.')) return
      try { setCode((await api.post('/desk/reset-code/' + person.id)).data.code) } catch (err) { fail(err) }
    }}>{code ? 'Hide code' : 'Generate password reset code'}</button>
    {code && <p className="break-all">Valid for 15 minutes · <code className="select-all">{code}</code></p>}
  </div>
}

export function Reset({ done }) {
  return <form className="space-y-4" onSubmit={async e => {
    e.preventDefault()
    const body = values(e)
    try {
      await api.post('/desk/reset-password', { ...body, code: body.code.trim() })
      toast.success('Password updated. Sign in again.')
      done()
    } catch (err) { fail(err) }
  }}>
    <h2 className="font-semibold text-white">Reset password</h2>
    <p className="text-sm text-slate-400">Ask your administrator for a one-time code after verifying your identity. Codes expire in 15 minutes. Admin accounts require operator assistance.</p>
    <label className="block">Email<input className={field} type="email" name="email" required /></label>
    <label className="block">Reset code<input className={field} autoComplete="one-time-code" name="code" required /></label>
    <label className="block">New password<input className={field} type="password" autoComplete="new-password" name="password" minLength={8} maxLength={72} required /></label>
    <button className={btn}>Reset password</button>
  </form>
}

export function RequestStats({ rows, search }) {
  return <div className="grid grid-cols-2 lg:grid-cols-5 gap-2">
    {['All', 'Pending', 'Approved', 'Rejected', 'Completed'].map(s =>
      <button key={s} className={card + ' text-left hover:border-blue-400'} onClick={() => search(s === 'All' ? '' : s)}>
        <span className="text-sm text-slate-400">{s}</span>
        <strong className="block text-xl">{rows.filter(r => s === 'All' || r.status === s).length}</strong>
      </button>)}
  </div>
}

export function Inventory({ assets, people, reload }) {
  const [item, edit] = useState(null)
  const [busy, setBusy] = useState(false)
  async function save(action, body) {
    if (action === 'delete' && !confirm('Delete ' + body.serial + '? An inventory backup will be saved.')) return
    setBusy(true)
    try {
      await api.post('/desk/inventory/' + action, body)
      edit(null)
      await reload()
      toast.success('Inventory updated')
    } catch (err) { fail(err) } finally { setBusy(false) }
  }
  return <>
    <div className="flex justify-between items-center"><p>{assets.length} assets · {assets.filter(a => a.owner).length} assigned</p>
      <button className={btn} onClick={() => edit({})}>+ Add asset</button></div>
    {item && <div className="fixed inset-0 z-50 bg-black/70 grid place-items-center p-3">
      <form role="dialog" aria-label="Asset details" className={card + ' w-full max-w-md max-h-full overflow-auto'} onSubmit={e => {
        e.preventDefault()
        const body = values(e)
        save(item.serial ? 'edit' : 'add', { ...body, owner: body.owner || null, expiry: body.expiry || null })
      }}>
        <h2 className="font-semibold">{item.serial ? 'Edit asset' : 'Add asset'}</h2>
        <label className="block">Serial number<input className={field} defaultValue={item.serial} readOnly={!!item.serial} name="serial" required pattern="[A-Za-z0-9_\-]{1,48}" /></label>
        <label className="block">Type<select className={field} name="kind" defaultValue={item.kind}>
          {['Laptop','Desktop','Monitor','Keyboard','Headset','Mobile','Software licence'].map(k => <option key={k}>{k}</option>)}</select></label>
        <label className="block">Model<input className={field} name="model" defaultValue={item.model} required maxLength={100} /></label>
        <label className="block">Assigned to<select className={field} name="owner" defaultValue={item.owner || ''}>
          <option value="">Unassigned / Return</option>
          {people.filter(p => !item.owner || p.id === item.owner).map(p => <option key={p.id} value={p.id}>{p.name} · {p.email}</option>)}</select></label>
        <label className="block">Condition<select className={field} name="condition" defaultValue={item.condition}><option>Good</option><option>Maintenance</option></select></label>
        <label className="block">Warranty / licence expiry<input type="date" className={field} name="expiry" defaultValue={item.expiry || ''} /></label>
        <div className="flex gap-4"><button disabled={busy} className={btn}>Save asset</button><button type="button" onClick={() => edit(null)}>Cancel</button></div>
      </form>
    </div>}
    <div className="grid md:grid-cols-2 xl:grid-cols-3 gap-3">{assets.map(a =>
      <article className={card + ' break-words'} key={a.serial}>
        <p className="text-slate-400 text-sm">{a.kind} · {a.serial}</p><h2 className="font-semibold">{a.model}</h2>
        <p>{a.owner ? 'Assigned to ' + (people.find(p => p.id === a.owner)?.name || 'employee') : a.condition === 'Good' ? 'Available' : a.condition}</p>
        <p className="text-xs text-slate-400">Expiry · {a.expiry || 'Not set'}</p>
        <div className="flex gap-4"><button className="text-blue-300" onClick={() => edit(a)}>Edit / {a.owner ? 'Return' : 'Assign'}</button>
          {!a.owner && <button disabled={busy} className="text-rose-300" onClick={() => save('delete', a)}>Delete</button>}</div>
      </article>)}</div>
  </>
}

export function Backups() {
  const [rows, setRows] = useState([])
  const [preview, setPreview] = useState(null)
  const [busy, setBusy] = useState(false)
  async function load() {
    try { setRows((await api.get('/desk/backups')).data) } catch (err) { fail(err) }
  }
  useEffect(() => { load() }, [])
  async function run(action, id) {
    setBusy(true)
    try {
      const url = '/desk/backups' + (id ? '/' + id : '')
      if (action === 'preview') {
        setPreview({ id, ...(await api.get(url)).data })
        return
      }
      if (id && !confirm('Restore missing assets as unassigned? Existing assets will stay unchanged.')) return
      await api.post(url, preview && id ? preview.missing.map(a => a.serial) : undefined)
      setPreview(null)
      toast.success(id ? 'Missing assets restored' : 'Inventory backup saved')
      await load()
    } catch (err) { fail(err) } finally { setBusy(false) }
  }
  return <section className="h-full overflow-auto p-5 sm:p-8 text-slate-100"><div className="max-w-4xl mx-auto space-y-4">
    <h1 className="text-2xl font-semibold">Backup & Recovery</h1>
    <p className="text-slate-400">Inventory only · Snapshots share the app database. Saved before Admin inventory changes. Recovery adds missing serials as unassigned and preserves existing records.</p>
    <button className={btn} disabled={busy} onClick={() => run('save')}>Back up inventory</button>
    {rows.length === 0 && <p>No inventory snapshots yet.</p>}
    {rows.map(row => <article key={row.id} className={card}>
      <div className="flex flex-wrap justify-between gap-3"><div>#{row.id} · {row.reason}
        <p className="text-sm text-slate-400">{new Date(row.created + 'Z').toLocaleString()} · {row.actor}</p></div>
        <button disabled={busy} className="text-blue-300" onClick={() => run('preview', row.id)}>Preview</button></div>
      {preview?.id === row.id && <div className="space-y-3">
        <p>{preview.items.length} saved · {preview.missing.length} missing</p>
        {preview.missing.map(a => <p key={a.serial}>{a.serial} · {a.model}</p>)}
        {!!preview.missing.length && <button className={btn} disabled={busy} onClick={() => run('restore', row.id)}>Restore missing assets</button>}
      </div>}
    </article>)}
  </div></section>
}
