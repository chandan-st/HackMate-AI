import { useEffect, useMemo, useState } from 'react'
import { api, errMsg } from '../lib/api'
import { Alert, Avatar, Badge, Button, Card, Empty, Input, PRIORITY, ProgressBar, STATUS, Select, Spinner } from './ui'

function TaskCard({ t, ws, onChange, onDelete }) {
  const [open, setOpen] = useState(false)
  const [note, setNote] = useState(t.blocker_note)
  const overdue = t.status !== 'done' && t.day < ws.current_day
  const deps = t.depends_on.length

  const setStatus = (status) => {
    if (status === 'blocked') { setOpen(true); onChange(t, { status, blocker_note: note }) } else onChange(t, { status })
  }

  return (
    <div className={`rounded-lg border bg-white p-3 shadow-xs ${t.status === 'done' ? 'border-slate-200 opacity-70' : overdue ? 'border-red-300' : 'border-slate-200'}`}>
      <div className="flex items-start gap-2">
        <input type="checkbox" className="mt-1 h-4 w-4 accent-brand-600" checked={t.status === 'done'}
          onChange={(e) => setStatus(e.target.checked ? 'done' : 'todo')} />
        <button className="min-w-0 flex-1 text-left" onClick={() => setOpen(!open)}>
          <div className={`text-sm font-medium ${t.status === 'done' ? 'line-through' : ''}`}>{t.title}</div>
        </button>
      </div>
      <div className="mt-2 flex flex-wrap items-center gap-1.5 pl-6">
        <Badge color={PRIORITY[t.priority]}>{t.priority}</Badge>
        {t.status !== 'todo' && t.status !== 'done' && <Badge color={STATUS[t.status].color}>{STATUS[t.status].label}</Badge>}
        {overdue && <Badge color="red">Overdue</Badge>}
        {deps > 0 && <Badge title="Depends on other tasks">⛓ {deps}</Badge>}
        <span className="ml-auto" title={t.assignee_name || 'Unassigned'}><Avatar name={t.assignee_name || '?'} size="h-5 w-5 text-[9px]" /></span>
      </div>
      {open && (
        <div className="mt-3 space-y-2 border-t border-slate-100 pt-3 pl-6">
          {t.description && <p className="text-sm text-slate-600">{t.description}</p>}
          {t.milestone && <p className="text-xs text-slate-500">🏁 {t.milestone}</p>}
          <div className="flex gap-2">
            <Select value={t.status} onChange={(e) => setStatus(e.target.value)} className="py-1 text-xs">
              {Object.entries(STATUS).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}
            </Select>
            <Select value={t.day} onChange={(e) => onChange(t, { day: Number(e.target.value) })} className="py-1 text-xs">
              {Array.from({ length: ws.hackathon_days }, (_, i) => <option key={i} value={i + 1}>Day {i + 1}</option>)}
            </Select>
          </div>
          <Select value={t.assignee_id ?? ''} onChange={(e) => onChange(t, { assignee_id: e.target.value ? Number(e.target.value) : null })} className="py-1 text-xs">
            <option value="">Unassigned</option>
            {ws.members.map((m) => <option key={m.user_id} value={m.user_id}>{m.name}</option>)}
          </Select>
          {t.status === 'blocked' && (
            <div className="flex gap-2">
              <Input placeholder="What's blocking you?" value={note} onChange={(e) => setNote(e.target.value)} className="py-1 text-xs" />
              <Button size="sm" variant="secondary" onClick={() => onChange(t, { blocker_note: note })}>Save</Button>
            </div>
          )}
          <button className="text-xs text-red-500 hover:underline" onClick={() => onDelete(t)}>Delete task</button>
        </div>
      )}
    </div>
  )
}

export default function TasksTab({ ws, user }) {
  const [tasks, setTasks] = useState(null)
  const [filter, setFilter] = useState('mine')
  const [error, setError] = useState('')
  const [adding, setAdding] = useState(false)
  const [form, setForm] = useState({ title: '', description: '', day: ws.current_day, priority: 'medium', assignee_id: user.id })

  useEffect(() => {
    api.get(`/workspaces/${ws.id}/tasks`).then((r) => setTasks(r.data)).catch((e) => setError(errMsg(e)))
  }, [ws.id])

  const visible = useMemo(() => {
    if (!tasks) return []
    if (filter === 'mine') return tasks.filter((t) => t.assignee_id === user.id)
    if (filter === 'all') return tasks
    return tasks.filter((t) => String(t.assignee_id) === filter)
  }, [tasks, filter, user.id])

  const update = async (t, patch) => {
    setTasks((ts) => ts.map((x) => (x.id === t.id ? { ...x, ...patch } : x)))
    try {
      const { data } = await api.patch(`/tasks/${t.id}`, patch)
      setTasks((ts) => ts.map((x) => (x.id === t.id ? data : x)))
    } catch (err) { setError(errMsg(err)) }
  }

  const remove = async (t) => {
    if (!window.confirm(`Delete "${t.title}"?`)) return
    try { await api.delete(`/tasks/${t.id}`); setTasks((ts) => ts.filter((x) => x.id !== t.id)) } catch (err) { setError(errMsg(err)) }
  }

  const add = async (e) => {
    e.preventDefault()
    try {
      const { data } = await api.post(`/workspaces/${ws.id}/tasks`, { ...form, day: Number(form.day), assignee_id: Number(form.assignee_id) || null })
      setTasks((ts) => [...ts, data]); setAdding(false); setForm({ ...form, title: '', description: '' })
    } catch (err) { setError(errMsg(err)) }
  }

  if (!tasks) return <div className="flex justify-center py-20 text-brand-600"><Spinner /></div>

  const done = visible.filter((t) => t.status === 'done').length
  const days = Array.from({ length: ws.hackathon_days }, (_, i) => i + 1)

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Daily tasks</h1>
          <p className="text-sm text-slate-500">Personalised daily targets from the Task Planning agent. Click a task for details.</p>
        </div>
        <div className="flex gap-2">
          <Select value={filter} onChange={(e) => setFilter(e.target.value)}>
            <option value="mine">My tasks</option>
            <option value="all">Whole team</option>
            {ws.members.map((m) => <option key={m.user_id} value={String(m.user_id)}>{m.name}</option>)}
          </Select>
          <Button onClick={() => setAdding(!adding)}>+ Task</Button>
        </div>
      </div>
      <Alert>{error}</Alert>

      {adding && (
        <Card className="p-4">
          <form onSubmit={add} className="grid gap-3 md:grid-cols-6">
            <div className="md:col-span-2"><Input placeholder="Task title" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} required autoFocus /></div>
            <div className="md:col-span-2"><Input placeholder="Description (optional)" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></div>
            <Select value={form.assignee_id} onChange={(e) => setForm({ ...form, assignee_id: e.target.value })}>
              {ws.members.map((m) => <option key={m.user_id} value={m.user_id}>{m.name}</option>)}
            </Select>
            <div className="flex gap-2">
              <Select value={form.day} onChange={(e) => setForm({ ...form, day: e.target.value })}>
                {days.map((d) => <option key={d} value={d}>Day {d}</option>)}
              </Select>
              <Button type="submit">Add</Button>
            </div>
          </form>
        </Card>
      )}

      {visible.length > 0 && (
        <Card className="flex items-center gap-4 p-4">
          <div className="text-sm font-medium">{done}/{visible.length} done</div>
          <ProgressBar value={(100 * done) / visible.length} />
        </Card>
      )}

      {visible.length === 0 ? (
        <Card><Empty icon="🗓️" title="No tasks here yet">Tasks appear once the owner generates the project plan on the Overview page. You can also add your own.</Empty></Card>
      ) : (
        <div className="flex gap-4 overflow-x-auto pb-4">
          {days.map((d) => {
            const list = visible.filter((t) => t.day === d)
            const today = d === ws.current_day
            return (
              <div key={d} className={`w-72 shrink-0 rounded-xl p-3 ${today ? 'bg-brand-50 ring-2 ring-brand-200' : 'bg-slate-100'}`}>
                <div className="mb-3 flex items-center justify-between px-1">
                  <div className="font-semibold">Day {d} {today && <Badge color="brand" className="ml-1">Today</Badge>}</div>
                  <span className="text-xs text-slate-500">{list.filter((t) => t.status === 'done').length}/{list.length}</span>
                </div>
                <div className="space-y-2">
                  {list.map((t) => <TaskCard key={t.id} t={t} ws={ws} onChange={update} onDelete={remove} />)}
                  {!list.length && <p className="px-1 text-xs text-slate-400">Nothing planned</p>}
                </div>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
