import { useState } from 'react'
import { api, errMsg } from '../lib/api'
import { Alert, Avatar, Badge, Button, Card, TRACK } from './ui'

export default function TeamTab({ ws, reload, isOwner, user }) {
  const [error, setError] = useState('')
  const notes = ws.blueprint?.collaboration_notes || []

  const remove = async (m) => {
    const self = m.user_id === user.id
    if (!window.confirm(self ? 'Leave this workspace?' : `Remove ${m.name} from the workspace? Their tasks become unassigned.`)) return
    try {
      await api.delete(`/workspaces/${ws.id}/members/${m.user_id}`)
      if (self) window.location.href = '/'
      else reload()
    } catch (err) { setError(errMsg(err)) }
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Team & roles</h1>
          <p className="text-sm text-slate-500">Roles assigned by the Team Allocation agent from each member’s skills, experience and interests.</p>
        </div>
        <div className="rounded-lg bg-white px-3 py-2 text-sm shadow-sm ring-1 ring-slate-200">
          Invite teammates with code <span className="font-mono font-bold text-brand-600">{ws.invite_code}</span>
        </div>
      </div>
      <Alert>{error}</Alert>

      <div className="grid gap-4 md:grid-cols-2">
        {ws.members.map((m) => {
          const tr = TRACK[m.track]
          return (
            <Card key={m.id} className="p-5">
              <div className="flex items-start gap-3">
                <Avatar name={m.name} size="h-11 w-11 text-sm" />
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-semibold">{m.name}</span>
                    {m.user_id === ws.owner_id && <Badge color="brand">Owner</Badge>}
                    <Badge>{m.experience}</Badge>
                  </div>
                  <div className="mt-0.5 text-sm font-medium text-slate-700">{tr && `${tr.icon} `}{m.role || <span className="text-slate-400">Role not assigned yet</span>}</div>
                </div>
                {m.user_id !== ws.owner_id && (isOwner || m.user_id === user.id) && (
                  <Button variant="ghost" size="sm" onClick={() => remove(m)}>{m.user_id === user.id ? 'Leave' : 'Remove'}</Button>
                )}
              </div>
              <div className="mt-3 flex flex-wrap gap-1">
                {m.skills.length ? m.skills.map((s) => <Badge key={s} color="blue">{s}</Badge>) : <span className="text-xs text-slate-400">No skills added yet</span>}
              </div>
              {m.rationale && <p className="mt-3 text-sm italic text-slate-500">“{m.rationale}”</p>}
              {m.responsibilities.length > 0 && (
                <div className="mt-3">
                  <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">Responsibilities</div>
                  <ul className="mt-1 list-disc space-y-0.5 pl-5 text-sm">{m.responsibilities.map((r, i) => <li key={i}>{r}</li>)}</ul>
                </div>
              )}
              {m.learning_focus.length > 0 && (
                <div className="mt-3">
                  <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">Learning focus</div>
                  <div className="mt-1 flex flex-wrap gap-1">{m.learning_focus.map((f) => <Badge key={f} color="brand">{f}</Badge>)}</div>
                </div>
              )}
            </Card>
          )
        })}
      </div>

      {notes.length > 0 && (
        <Card className="p-5">
          <h3 className="font-semibold">Collaboration guidelines</h3>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-slate-700">{notes.map((n, i) => <li key={i}>{n}</li>)}</ul>
        </Card>
      )}
    </div>
  )
}
