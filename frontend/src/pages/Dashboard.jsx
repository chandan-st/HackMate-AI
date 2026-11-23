import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, errMsg } from '../lib/api'
import { useAuth } from '../lib/auth'
import { Alert, Avatar, Badge, Button, Card, CardHeader, Empty, Input, Spinner, Textarea } from '../components/ui'

export default function Dashboard() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [items, setItems] = useState(null)
  const [error, setError] = useState('')
  const [form, setForm] = useState({ name: '', problem_statement: '', hackathon_days: 3 })
  const [code, setCode] = useState('')
  const [busy, setBusy] = useState('')

  useEffect(() => {
    api.get('/workspaces').then((r) => setItems(r.data)).catch((e) => setError(errMsg(e)))
  }, [])

  const create = async (e) => {
    e.preventDefault()
    setBusy('create'); setError('')
    try {
      const { data } = await api.post('/workspaces', { ...form, hackathon_days: Number(form.hackathon_days) })
      navigate(`/w/${data.id}`)
    } catch (err) { setError(errMsg(err)) } finally { setBusy('') }
  }

  const join = async (e) => {
    e.preventDefault()
    setBusy('join'); setError('')
    try {
      const { data } = await api.post('/workspaces/join', { invite_code: code })
      navigate(`/w/${data.id}`)
    } catch (err) { setError(errMsg(err)) } finally { setBusy('') }
  }

  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
          <div className="text-lg font-bold text-brand-600">⚡ HackMate AI</div>
          <div className="flex items-center gap-3">
            <Avatar name={user.name} />
            <span className="hidden text-sm font-medium sm:block">{user.name}</span>
            <Button variant="ghost" size="sm" onClick={logout}>Log out</Button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-6 px-4 py-8">
        <div>
          <h1 className="text-2xl font-bold">Your hackathon workspaces</h1>
          <p className="text-sm text-slate-500">Create a workspace for your team, or join one with an invite code.</p>
        </div>
        <Alert>{error}</Alert>

        <div className="grid gap-6 lg:grid-cols-3">
          <div className="space-y-4 lg:col-span-2">
            {items === null ? (
              <div className="flex justify-center py-10 text-brand-600"><Spinner /></div>
            ) : items.length === 0 ? (
              <Card><Empty icon="🚀" title="No workspaces yet">Create one on the right and invite your teammates with the code.</Empty></Card>
            ) : (
              <div className="grid gap-4 sm:grid-cols-2">
                {items.map((w) => (
                  <Link key={w.id} to={`/w/${w.id}`}>
                    <Card className="h-full p-5 transition hover:border-brand-300 hover:shadow-md">
                      <div className="flex items-start justify-between gap-2">
                        <h3 className="font-semibold">{w.name}</h3>
                        {w.owner_id === user.id && <Badge color="brand">Owner</Badge>}
                      </div>
                      <p className="mt-1 text-sm text-slate-500">{w.member_count} member{w.member_count !== 1 && 's'} · {w.hackathon_days}-day hackathon</p>
                      <div className="mt-4 flex flex-wrap gap-2">
                        {w.has_plan ? <Badge color="green">Plan generated</Badge> : <Badge color="amber">Needs planning</Badge>}
                        {w.my_role && <Badge>{w.my_role}</Badge>}
                      </div>
                    </Card>
                  </Link>
                ))}
              </div>
            )}
          </div>

          <div className="space-y-6">
            <Card>
              <CardHeader title="New workspace" subtitle="You can edit the problem statement later." />
              <form onSubmit={create} className="space-y-3 p-5">
                <Input label="Team / project name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
                <Textarea label="Problem statement" rows={4} value={form.problem_statement}
                  onChange={(e) => setForm({ ...form, problem_statement: e.target.value })} placeholder="Paste the hackathon problem statement…" />
                <Input label="Hackathon length (days)" type="number" min={1} max={14} value={form.hackathon_days}
                  onChange={(e) => setForm({ ...form, hackathon_days: e.target.value })} />
                <Button type="submit" loading={busy === 'create'} className="w-full">Create workspace</Button>
              </form>
            </Card>
            <Card>
              <CardHeader title="Join a team" />
              <form onSubmit={join} className="flex gap-2 p-5">
                <Input placeholder="Invite code" value={code} onChange={(e) => setCode(e.target.value)} required className="uppercase" />
                <Button type="submit" variant="secondary" loading={busy === 'join'}>Join</Button>
              </form>
            </Card>
          </div>
        </div>
      </main>
    </div>
  )
}
