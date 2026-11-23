import { useEffect, useRef, useState } from 'react'
import { api, errMsg, wsUrl } from '../lib/api'
import { Alert, Avatar, Badge, Button, Card, Markdown, Spinner } from './ui'

export default function ChatTab({ ws, user }) {
  const [msgs, setMsgs] = useState([])
  const [online, setOnline] = useState([])
  const [input, setInput] = useState('')
  const [aiTyping, setAiTyping] = useState(false)
  const [typing, setTyping] = useState('')
  const [status, setStatus] = useState('connecting')
  const [error, setError] = useState('')
  const [summarizing, setSummarizing] = useState(false)
  const sock = useRef(null)
  const bottom = useRef(null)
  const lastTyping = useRef(0)
  const typingTimer = useRef(null)

  useEffect(() => {
    let closed = false
    let retry
    api.get(`/workspaces/${ws.id}/chat/messages`).then((r) => setMsgs(r.data)).catch((e) => setError(errMsg(e)))

    const connect = () => {
      const s = new WebSocket(wsUrl(`/workspaces/${ws.id}/chat/ws`))
      sock.current = s
      s.onopen = () => setStatus('online')
      s.onmessage = (e) => {
        const data = JSON.parse(e.data)
        if (data.type === 'message') setMsgs((m) => (m.some((x) => x.id === data.message.id) ? m : [...m, data.message]))
        else if (data.type === 'presence') setOnline(data.online)
        else if (data.type === 'ai_typing') setAiTyping(data.value)
        else if (data.type === 'typing' && data.name !== user.name) {
          setTyping(data.name)
          clearTimeout(typingTimer.current)
          typingTimer.current = setTimeout(() => setTyping(''), 2500)
        }
      }
      s.onclose = (e) => {
        if (closed) return
        if (e.code === 4401) { setStatus('denied'); return }
        setStatus('reconnecting')
        retry = setTimeout(connect, 2000)
      }
    }
    connect()
    return () => { closed = true; clearTimeout(retry); sock.current?.close() }
  }, [ws.id, user.name])

  useEffect(() => { bottom.current?.scrollIntoView({ behavior: 'smooth' }) }, [msgs, aiTyping])

  const send = (e) => {
    e.preventDefault()
    const content = input.trim()
    if (!content || sock.current?.readyState !== WebSocket.OPEN) return
    sock.current.send(JSON.stringify({ content }))
    setInput('')
  }

  const onType = (v) => {
    setInput(v)
    if (Date.now() - lastTyping.current > 1500 && sock.current?.readyState === WebSocket.OPEN) {
      lastTyping.current = Date.now()
      sock.current.send(JSON.stringify({ type: 'typing' }))
    }
  }

  const summarize = async () => {
    setSummarizing(true); setError('')
    try { await api.post(`/workspaces/${ws.id}/chat/summarize`) } catch (err) { setError(errMsg(err)) } finally { setSummarizing(false) }
  }

  return (
    <div className="mx-auto flex h-[calc(100vh-4rem)] max-w-4xl flex-col">
      <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Team chat</h1>
          <p className="text-sm text-slate-500">Mention <code className="rounded bg-slate-100 px-1 text-brand-700">@ai</code> to ask the HackMate collaboration assistant. It knows your plan, roles and blockers.</p>
        </div>
        <div className="flex items-center gap-2">
          <Badge color={status === 'online' ? 'green' : status === 'denied' ? 'red' : 'amber'}>{status === 'online' ? `● ${online.length} online` : status}</Badge>
          <Button variant="secondary" size="sm" onClick={summarize} loading={summarizing}>📝 Summarise discussion</Button>
        </div>
      </div>
      <Alert>{error}</Alert>

      <Card className="flex min-h-0 flex-1 flex-col">
        <div className="flex-1 space-y-4 overflow-y-auto p-5">
          {msgs.length === 0 && <p className="py-10 text-center text-sm text-slate-400">No messages yet. Say hi, or try “@ai how should we split the API work?”</p>}
          {msgs.map((m) => {
            const mine = m.user_id === user.id
            if (m.kind === 'summary') {
              return <div key={m.id} className="rounded-xl border border-brand-200 bg-brand-50 p-4"><Markdown>{m.content}</Markdown></div>
            }
            return (
              <div key={m.id} className={`flex gap-3 ${mine ? 'flex-row-reverse' : ''}`}>
                {m.is_ai ? <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-brand-600 text-sm">⚡</span> : <Avatar name={m.sender_name} />}
                <div className={`max-w-[80%] ${mine ? 'items-end text-right' : ''}`}>
                  <div className="mb-0.5 text-xs text-slate-500">
                    <b className="text-slate-700">{m.sender_name}</b> · {new Date(m.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                  </div>
                  <div className={`inline-block rounded-2xl px-4 py-2 text-left ${mine ? 'bg-brand-600 text-white' : m.is_ai ? 'bg-white ring-1 ring-brand-200' : 'bg-slate-100'}`}>
                    {m.is_ai ? <Markdown>{m.content}</Markdown> : <p className="whitespace-pre-wrap text-sm">{m.content}</p>}
                  </div>
                </div>
              </div>
            )
          })}
          {aiTyping && <div className="flex items-center gap-2 text-sm text-brand-600"><Spinner className="h-4 w-4" /> HackMate AI is thinking…</div>}
          <div ref={bottom} />
        </div>
        <div className="h-5 px-5 text-xs text-slate-400">{typing && `${typing} is typing…`}</div>
        <form onSubmit={send} className="flex gap-2 border-t border-slate-200 p-3">
          <input value={input} onChange={(e) => onType(e.target.value)} placeholder="Message the team… (use @ai for help)"
            className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-500" />
          <Button type="submit" disabled={!input.trim() || status !== 'online'}>Send</Button>
        </form>
      </Card>
    </div>
  )
}
