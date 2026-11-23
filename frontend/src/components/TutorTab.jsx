import { useEffect, useRef, useState } from 'react'
import { api, errMsg } from '../lib/api'
import { Alert, Badge, Button, Card, Markdown, Spinner, TRACK } from './ui'

const TUTOR_NAMES = { frontend: 'Frontend Tutor', backend: 'Backend Tutor', ai: 'AI/ML Tutor', cloud: 'Cloud Tutor' }

const QUICK = [
  ['🗺️ Learning roadmap', 'Create a personalised, time-boxed learning roadmap for my role and tasks in this hackathon.'],
  ['▶️ Start my next task', 'Walk me step by step through implementing my next open task, with code examples.'],
  ['🏋️ Practice exercises', 'Give me 3 short practice exercises (with hints) on the technologies I need for my tasks.'],
  ['🐞 Debug help', 'I have a bug. Ask me for the error message and relevant code, then help me find the root cause.'],
]

export default function TutorTab({ ws, me }) {
  const [msgs, setMsgs] = useState(null)
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const bottom = useRef(null)
  const track = TRACK[me?.track]
  const name = TUTOR_NAMES[me?.track] || 'Project Tutor'

  useEffect(() => {
    api.get(`/workspaces/${ws.id}/tutor/messages`).then((r) => setMsgs(r.data)).catch((e) => setError(errMsg(e)))
  }, [ws.id])
  useEffect(() => { bottom.current?.scrollIntoView({ behavior: 'smooth' }) }, [msgs, busy])

  const send = async (text) => {
    const content = (text ?? input).trim()
    if (!content || busy) return
    setInput(''); setBusy(true); setError('')
    setMsgs((m) => [...m, { id: `tmp-${Date.now()}`, role: 'user', content, sources: [] }])
    try {
      const { data } = await api.post(`/workspaces/${ws.id}/tutor/messages`, { content })
      setMsgs((m) => [...m.filter((x) => !String(x.id).startsWith('tmp-')), ...data])
    } catch (err) {
      setError(errMsg(err))
      setMsgs((m) => m.filter((x) => !String(x.id).startsWith('tmp-')))
      setInput(content)
    } finally { setBusy(false) }
  }

  const reset = async () => {
    if (!window.confirm('Clear your conversation with the tutor?')) return
    await api.delete(`/workspaces/${ws.id}/tutor/messages`)
    setMsgs([])
  }

  return (
    <div className="mx-auto flex h-[calc(100vh-4rem)] max-w-4xl flex-col">
      <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">{track?.icon || '🎓'} {name}</h1>
          <p className="text-sm text-slate-500">
            Personal mentor for <b>{me?.role || 'your role'}</b>, grounded in your tasks and the team’s knowledge base.
          </p>
        </div>
        <div className="flex items-center gap-2">
          {(me?.learning_focus || []).slice(0, 3).map((f) => <Badge key={f} color="brand">{f}</Badge>)}
          {msgs?.length > 0 && <Button variant="ghost" size="sm" onClick={reset}>Reset</Button>}
        </div>
      </div>
      <Alert>{error}</Alert>

      <Card className="flex min-h-0 flex-1 flex-col">
        <div className="flex-1 space-y-4 overflow-y-auto p-5">
          {msgs === null ? <div className="flex justify-center py-10 text-brand-600"><Spinner /></div> : msgs.length === 0 ? (
            <div className="py-6 text-center">
              <div className="text-4xl">{track?.icon || '🎓'}</div>
              <h3 className="mt-2 font-semibold">Hi! I’m your {name}.</h3>
              <p className="mx-auto mt-1 max-w-md text-sm text-slate-500">Ask me to explain a concept, guide you through a task, review code or debug an error.</p>
              <div className="mx-auto mt-6 grid max-w-xl gap-2 sm:grid-cols-2">
                {QUICK.map(([label, prompt]) => (
                  <button key={label} onClick={() => send(prompt)} className="rounded-lg border border-slate-200 p-3 text-left text-sm hover:border-brand-300 hover:bg-brand-50">{label}</button>
                ))}
              </div>
            </div>
          ) : msgs.map((m) => (
            <div key={m.id} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[85%] rounded-2xl px-4 py-3 ${m.role === 'user' ? 'bg-brand-600 text-white' : 'bg-slate-50 ring-1 ring-slate-200'}`}>
                {m.role === 'user' ? <p className="whitespace-pre-wrap text-sm">{m.content}</p> : <Markdown>{m.content}</Markdown>}
                {m.sources?.length > 0 && (
                  <details className="mt-2 text-xs text-slate-500">
                    <summary className="cursor-pointer">📎 {m.sources.length} source{m.sources.length > 1 && 's'} retrieved</summary>
                    <ul className="mt-1 space-y-1">
                      {m.sources.map((s, i) => <li key={i}><b>[{i + 1}] {s.source}</b> <span className="text-slate-400">({s.score})</span> — {s.excerpt}…</li>)}
                    </ul>
                  </details>
                )}
              </div>
            </div>
          ))}
          {busy && <div className="flex items-center gap-2 text-sm text-slate-500"><Spinner className="h-4 w-4" /> {name} is thinking…</div>}
          <div ref={bottom} />
        </div>
        {msgs?.length > 0 && (
          <div className="flex gap-2 overflow-x-auto border-t border-slate-100 px-4 py-2">
            {QUICK.map(([label, prompt]) => (
              <button key={label} disabled={busy} onClick={() => send(prompt)} className="shrink-0 rounded-full border border-slate-200 px-3 py-1 text-xs hover:bg-slate-50 disabled:opacity-50">{label}</button>
            ))}
          </div>
        )}
        <form onSubmit={(e) => { e.preventDefault(); send() }} className="flex gap-2 border-t border-slate-200 p-3">
          <textarea rows={1} value={input} onChange={(e) => setInput(e.target.value)} placeholder="Ask your tutor anything…"
            onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send() } }}
            className="flex-1 resize-none rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-500" />
          <Button type="submit" disabled={!input.trim()} loading={busy}>Send</Button>
        </form>
      </Card>
    </div>
  )
}
