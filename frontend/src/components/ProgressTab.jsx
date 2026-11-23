import { useEffect, useState } from 'react'
import { api, errMsg } from '../lib/api'
import { Alert, Avatar, Badge, Button, Card, CardHeader, Empty, ProgressBar, Spinner } from './ui'

const HEALTH = {
  on_track: ['green', '🟢 On track'],
  at_risk: ['amber', '🟠 At risk'],
  off_track: ['red', '🔴 Off track'],
}

function Stat({ label, value, sub, tone = 'text-ink' }) {
  return (
    <Card className="p-4">
      <div className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</div>
      <div className={`mt-1 text-2xl font-bold ${tone}`}>{value}</div>
      {sub && <div className="text-xs text-slate-500">{sub}</div>}
    </Card>
  )
}

export default function ProgressTab({ ws, isOwner }) {
  const [data, setData] = useState(null)
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [changes, setChanges] = useState(null)

  const load = () => api.get(`/workspaces/${ws.id}/progress`).then((r) => setData(r.data)).catch((e) => setError(errMsg(e)))
  useEffect(() => { load() }, [ws.id]) // eslint-disable-line react-hooks/exhaustive-deps

  const analyze = async () => {
    setBusy('analyze'); setError('')
    try { const { data } = await api.post(`/workspaces/${ws.id}/progress/analyze`); setData(data) } catch (err) { setError(errMsg(err)) } finally { setBusy('') }
  }

  const reschedule = async () => {
    setBusy('reschedule'); setError('')
    try { const { data } = await api.post(`/workspaces/${ws.id}/progress/reschedule`); setChanges(data.changes); await load() } catch (err) { setError(errMsg(err)) } finally { setBusy('') }
  }

  if (!data) return <div className="flex justify-center py-20 text-brand-600"><Spinner /></div>
  const { stats, report } = data
  if (!stats.total) return <Card className="mx-auto max-w-4xl"><Empty icon="📈" title="Nothing to track yet">Generate the project plan to start tracking progress.</Empty></Card>

  const behind = stats.completion_pct < stats.expected_pct - 10
  const maxDay = Math.max(...stats.per_day.map((d) => d.total), 1)

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Progress & analytics</h1>
          <p className="text-sm text-slate-500">The Progress Monitoring agent tracks completion, delays and blockers, and recommends adjustments.</p>
        </div>
        <div className="flex gap-2">
          {isOwner && stats.overdue_count > 0 && <Button variant="secondary" onClick={reschedule} loading={busy === 'reschedule'}>🔁 Apply reschedule</Button>}
          <Button onClick={analyze} loading={busy === 'analyze'}>🤖 Run AI progress review</Button>
        </div>
      </div>
      <Alert>{error}</Alert>
      {changes && (
        <Alert kind="info">
          {changes.length ? <>Moved {changes.length} overdue task(s): {changes.map((c) => `“${c.title}” day ${c.from_day}→${c.to_day}`).join('; ')}</> : 'No overdue tasks to move.'}
        </Alert>
      )}

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Stat label="Completion" value={`${stats.completion_pct}%`} sub={`expected ~${stats.expected_pct}% by now`} tone={behind ? 'text-amber-600' : 'text-emerald-600'} />
        <Stat label="Tasks done" value={`${stats.done}/${stats.total}`} sub={`Day ${stats.current_day} of ${stats.days}`} />
        <Stat label="Overdue" value={stats.overdue_count} tone={stats.overdue_count ? 'text-red-600' : 'text-ink'} />
        <Stat label="Blocked" value={stats.blocked_count} tone={stats.blocked_count ? 'text-red-600' : 'text-ink'} />
      </div>

      {report && (
        <Card>
          <CardHeader title="AI progress review" subtitle={`Generated ${new Date(report.generated_at).toLocaleString()}${report.mode === 'offline' ? ' · offline mode' : ''}`}
            action={<Badge color={HEALTH[report.health]?.[0]}>{HEALTH[report.health]?.[1]}</Badge>} />
          <div className="space-y-4 p-5">
            <p className="text-sm text-slate-700">{report.summary}</p>
            <div className="grid gap-4 md:grid-cols-3">
              {[['✅ Highlights', report.highlights], ['⛔ Blockers', report.blockers], ['💡 Recommendations', report.recommendations]].map(([t, items]) => (
                <div key={t} className="rounded-lg bg-slate-50 p-3">
                  <div className="mb-2 text-sm font-semibold">{t}</div>
                  {items?.length ? <ul className="list-disc space-y-1 pl-4 text-sm text-slate-700">{items.map((x, i) => <li key={i}>{x}</li>)}</ul> : <p className="text-sm text-slate-400">None</p>}
                </div>
              ))}
            </div>
          </div>
        </Card>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader title="Individual progress" />
          <div className="divide-y divide-slate-100">
            {stats.members.map((m) => (
              <div key={m.user_id} className="flex items-center gap-4 px-5 py-3">
                <Avatar name={m.name} />
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-sm font-medium">{m.name}</span>
                    <span className="truncate text-xs text-slate-500">{m.role}</span>
                  </div>
                  <ProgressBar value={m.pct} className="mt-1.5" color={m.pct >= stats.expected_pct - 10 ? 'bg-emerald-500' : 'bg-amber-500'} />
                </div>
                <div className="w-28 text-right text-xs text-slate-500">
                  <div className="font-semibold text-ink">{m.done}/{m.total} · {m.pct}%</div>
                  {(m.overdue > 0 || m.blocked > 0) && <div className="text-red-500">{m.overdue > 0 && `${m.overdue} overdue `}{m.blocked > 0 && `${m.blocked} blocked`}</div>}
                </div>
              </div>
            ))}
          </div>
        </Card>
        <Card>
          <CardHeader title="Tasks per day" />
          <div className="flex h-48 items-end gap-3 p-5">
            {stats.per_day.map((d) => (
              <div key={d.day} className="flex flex-1 flex-col items-center gap-1">
                <div className="text-[10px] text-slate-500">{d.done}/{d.total}</div>
                <div className="relative w-full overflow-hidden rounded-t bg-slate-200" style={{ height: `${(100 * d.total) / maxDay}%`, minHeight: 4 }}>
                  <div className="absolute bottom-0 w-full bg-brand-500" style={{ height: d.total ? `${(100 * d.done) / d.total}%` : 0 }} />
                </div>
                <div className={`text-xs ${d.day === stats.current_day ? 'font-bold text-brand-700' : 'text-slate-500'}`}>D{d.day}</div>
              </div>
            ))}
          </div>
        </Card>
      </div>

      {(stats.blocked_tasks.length > 0 || stats.overdue_tasks.length > 0) && (
        <Card>
          <CardHeader title="Needs attention" />
          <div className="divide-y divide-slate-100">
            {[...stats.blocked_tasks.map((t) => ({ ...t, kind: 'blocked' })), ...stats.overdue_tasks.filter((t) => !stats.blocked_tasks.some((b) => b.id === t.id)).map((t) => ({ ...t, kind: 'overdue' }))].map((t) => (
              <div key={`${t.kind}-${t.id}`} className="flex flex-wrap items-center gap-2 px-5 py-3 text-sm">
                <Badge color={t.kind === 'blocked' ? 'red' : 'amber'}>{t.kind}</Badge>
                <span className="font-medium">{t.title}</span>
                <span className="text-slate-500">· {t.assignee} · Day {t.day}</span>
                {t.blocker_note && <span className="text-slate-500">— {t.blocker_note}</span>}
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  )
}
