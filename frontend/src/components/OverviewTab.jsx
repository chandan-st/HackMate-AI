import { useEffect, useState } from 'react'
import { api, errMsg } from '../lib/api'
import { Alert, Badge, Button, Card, CardHeader, Input, Select, Spinner, Textarea } from './ui'

const AGENTS = ['Problem Analyzer', 'Technical Architect', 'Team Allocation', 'Task Planning']

function ProfileCard({ ws, me, setWs }) {
  const [form, setForm] = useState({ skills: (me.skills || []).join(', '), experience: me.experience, interests: me.interests })
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState('')

  const save = async (e) => {
    e.preventDefault()
    setBusy(true); setMsg('')
    try {
      const { data } = await api.put(`/workspaces/${ws.id}/profile`, {
        skills: form.skills.split(',').map((s) => s.trim()).filter(Boolean), experience: form.experience, interests: form.interests,
      })
      setWs({ ...ws, members: ws.members.map((m) => (m.id === data.id ? data : m)) })
      setMsg('Saved')
    } catch (err) { setMsg(errMsg(err)) } finally { setBusy(false) }
  }

  return (
    <Card>
      <CardHeader title="Your skills profile" subtitle="Used by the Team Allocation agent to assign roles." />
      <form onSubmit={save} className="space-y-3 p-5">
        <Input label="Skills (comma separated)" placeholder="React, Python, Docker, PyTorch…" value={form.skills}
          onChange={(e) => setForm({ ...form, skills: e.target.value })} />
        <Select label="Experience" value={form.experience} onChange={(e) => setForm({ ...form, experience: e.target.value })}>
          <option value="beginner">Beginner</option><option value="intermediate">Intermediate</option><option value="advanced">Advanced</option>
        </Select>
        <Input label="Interests / what you want to learn" value={form.interests} onChange={(e) => setForm({ ...form, interests: e.target.value })} />
        <div className="flex items-center gap-3">
          <Button type="submit" variant="secondary" loading={busy}>Save profile</Button>
          {msg && <span className="text-sm text-slate-500">{msg}</span>}
        </div>
      </form>
    </Card>
  )
}

function SetupCard({ ws, setWs, isOwner }) {
  const [form, setForm] = useState({ problem_statement: ws.problem_statement, hackathon_days: ws.hackathon_days, start_date: ws.start_date })
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [step, setStep] = useState(-1)

  useEffect(() => {
    if (step < 0 || step >= AGENTS.length - 1) return
    const t = setTimeout(() => setStep((s) => s + 1), 4000)
    return () => clearTimeout(t)
  }, [step])

  const dirty = form.problem_statement !== ws.problem_statement || Number(form.hackathon_days) !== ws.hackathon_days || form.start_date !== ws.start_date

  const generate = async () => {
    setBusy(true); setError(''); setStep(0)
    try {
      if (dirty) {
        const { data } = await api.patch(`/workspaces/${ws.id}`, { ...form, hackathon_days: Number(form.hackathon_days) })
        setWs(data)
      }
      const { data } = await api.post(`/workspaces/${ws.id}/generate`)
      setWs(data)
    } catch (err) { setError(errMsg(err)) } finally { setBusy(false); setStep(-1) }
  }

  const save = async () => {
    setBusy(true); setError('')
    try {
      const { data } = await api.patch(`/workspaces/${ws.id}`, { ...form, hackathon_days: Number(form.hackathon_days) })
      setWs(data)
    } catch (err) { setError(errMsg(err)) } finally { setBusy(false) }
  }

  const unprofiled = ws.members.filter((m) => !m.skills?.length)

  return (
    <Card>
      <CardHeader title="Problem statement" subtitle={isOwner ? 'Paste the challenge, then let the agents plan the project.' : 'Set by the workspace owner.'}
        action={<div className="text-right text-xs text-slate-500">Invite code<div className="font-mono text-base font-bold tracking-wider text-brand-600">{ws.invite_code}</div></div>} />
      <div className="space-y-3 p-5">
        <Alert>{error}</Alert>
        <Textarea rows={7} value={form.problem_statement} disabled={!isOwner || busy}
          onChange={(e) => setForm({ ...form, problem_statement: e.target.value })} placeholder="Describe the hackathon challenge…" />
        <div className="grid gap-3 sm:grid-cols-2">
          <Input label="Hackathon length (days)" type="number" min={1} max={14} value={form.hackathon_days} disabled={!isOwner || busy}
            onChange={(e) => setForm({ ...form, hackathon_days: e.target.value })} />
          <Input label="Start date" type="date" value={form.start_date} disabled={!isOwner || busy}
            onChange={(e) => setForm({ ...form, start_date: e.target.value })} />
        </div>
        {isOwner && unprofiled.length > 0 && (
          <Alert kind="warn">Waiting on skills from: {unprofiled.map((m) => m.name).join(', ')}. Roles are assigned better when everyone fills in their profile.</Alert>
        )}
        {isOwner && (
          <div className="flex flex-wrap items-center gap-3">
            <Button onClick={generate} loading={busy && step >= 0}>{ws.blueprint ? '♻️ Regenerate plan' : '✨ Generate project plan'}</Button>
            {dirty && <Button variant="secondary" onClick={save} disabled={busy}>Save changes</Button>}
            {ws.blueprint && !busy && <span className="text-xs text-slate-500">Regenerating replaces roles and all tasks.</span>}
          </div>
        )}
        {step >= 0 && (
          <div className="grid gap-2 rounded-lg bg-brand-50 p-3 sm:grid-cols-4">
            {AGENTS.map((a, i) => (
              <div key={a} className={`flex items-center gap-2 text-xs font-medium ${i <= step ? 'text-brand-700' : 'text-slate-400'}`}>
                {i < step ? '✓' : i === step ? <Spinner className="h-3.5 w-3.5" /> : '○'} {a}
              </div>
            ))}
          </div>
        )}
      </div>
    </Card>
  )
}

function List({ items }) {
  if (!items?.length) return <p className="text-sm text-slate-400">—</p>
  return <ul className="list-disc space-y-1 pl-5 text-sm text-slate-700">{items.map((x, i) => <li key={i}>{x}</li>)}</ul>
}

function Blueprint({ bp }) {
  const a = bp.analysis
  const arch = bp.architecture
  const stack = [['Frontend', arch.frontend], ['Backend', arch.backend], ['Database', arch.database], ['AI / ML', arch.ai_ml], ['Cloud & DevOps', arch.cloud_devops]]
  const modes = Object.values(bp.modes || {})
  return (
    <div className="space-y-6">
      <Card className="p-6">
        <div className="flex flex-wrap items-center gap-2">
          <Badge color="brand">{a.domain}</Badge>
          {modes.includes('offline') && <Badge color="amber">Some agents ran in offline mode</Badge>}
        </div>
        <h2 className="mt-2 text-2xl font-bold">{a.title}</h2>
        <p className="mt-2 text-slate-600">{a.summary}</p>
        <div className="mt-5 grid gap-6 md:grid-cols-2">
          <div><h4 className="mb-2 text-sm font-semibold">Objectives</h4><List items={a.objectives} /></div>
          <div><h4 className="mb-2 text-sm font-semibold">Target users</h4><List items={a.target_users} /></div>
        </div>
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader title="MVP features" subtitle="What to build first" />
          <div className="divide-y divide-slate-100">
            {a.mvp_features.map((f, i) => (
              <div key={i} className="flex gap-3 px-5 py-3">
                <Badge color={f.priority === 'must' ? 'red' : f.priority === 'should' ? 'amber' : 'slate'} className="h-fit">{f.priority}</Badge>
                <div><div className="text-sm font-medium">{f.name}</div><div className="text-sm text-slate-500">{f.description}</div></div>
              </div>
            ))}
          </div>
          {a.stretch_features?.length > 0 && <div className="border-t border-slate-100 px-5 py-3 text-sm text-slate-500"><span className="font-medium text-slate-700">Stretch: </span>{a.stretch_features.join(' · ')}</div>}
        </Card>
        <Card>
          <CardHeader title="Requirements" />
          <div className="space-y-4 p-5">
            <div><h4 className="mb-2 text-sm font-semibold">Functional</h4><List items={a.functional_requirements} /></div>
            <div><h4 className="mb-2 text-sm font-semibold">Non-functional</h4><List items={a.non_functional_requirements} /></div>
            <div><h4 className="mb-2 text-sm font-semibold">Risks</h4><List items={a.risks} /></div>
          </div>
        </Card>
      </div>

      <Card>
        <CardHeader title="Recommended stack & architecture" subtitle={arch.overview} />
        <div className="grid gap-4 p-5 sm:grid-cols-2 lg:grid-cols-5">
          {stack.map(([label, items]) => (
            <div key={label} className="rounded-lg bg-slate-50 p-3">
              <div className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">{label}</div>
              {(items || []).map((t) => (
                <div key={t.name} className="mb-2"><div className="text-sm font-medium">{t.name}</div><div className="text-xs text-slate-500">{t.purpose}</div></div>
              ))}
            </div>
          ))}
        </div>
        <div className="grid gap-6 border-t border-slate-100 p-5 lg:grid-cols-3">
          <div>
            <h4 className="mb-2 text-sm font-semibold">Components</h4>
            <div className="space-y-2">
              {arch.components.map((c) => (
                <div key={c.name} className="rounded-lg border border-slate-200 p-3">
                  <div className="text-sm font-medium">{c.name}</div>
                  <div className="text-xs text-slate-500">{c.responsibility}</div>
                  <div className="mt-1 flex flex-wrap gap-1">{c.technologies.map((t) => <Badge key={t}>{t}</Badge>)}</div>
                </div>
              ))}
            </div>
          </div>
          <div>
            <h4 className="mb-2 text-sm font-semibold">Data flow</h4>
            <ol className="space-y-2">
              {arch.data_flow.map((s, i) => (
                <li key={i} className="flex gap-2 text-sm"><span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-brand-100 text-xs font-semibold text-brand-700">{i + 1}</span>{s}</li>
              ))}
            </ol>
          </div>
          <div>
            <h4 className="mb-2 text-sm font-semibold">Key API endpoints</h4>
            <div className="space-y-1">{arch.api_endpoints.map((e, i) => <div key={i} className="rounded bg-slate-900 px-2 py-1 font-mono text-xs text-slate-100">{e}</div>)}</div>
          </div>
        </div>
      </Card>

      {bp.milestones?.length > 0 && (
        <Card>
          <CardHeader title="Milestones" />
          <div className="flex flex-col gap-4 p-5 sm:flex-row">
            {bp.milestones.map((m, i) => (
              <div key={i} className="flex-1 rounded-lg border-l-4 border-brand-500 bg-brand-50/50 p-3">
                <div className="text-xs font-semibold text-brand-700">Day {m.day}</div>
                <div className="font-medium">{m.name}</div>
                <div className="text-sm text-slate-500">{m.description}</div>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  )
}

export default function OverviewTab({ ws, setWs, me, isOwner }) {
  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Project overview</h1>
        <p className="text-sm text-slate-500">Four agents turn the problem statement into a blueprint, a stack, roles and a daily plan.</p>
      </div>
      {!ws.llm_enabled && (
        <Alert kind="info">Running in <b>offline mode</b>: agents use built-in heuristics. Add <code>LLM_API_KEY</code> to <code>backend/.env</code> to use Llama 3 for much richer plans, tutoring and chat.</Alert>
      )}
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2"><SetupCard key={ws.id} ws={ws} setWs={setWs} isOwner={isOwner} /></div>
        {me && <ProfileCard ws={ws} me={me} setWs={setWs} />}
      </div>
      {ws.blueprint ? <Blueprint bp={ws.blueprint} /> : (
        <Card className="p-10 text-center text-sm text-slate-500">
          No plan yet. {isOwner ? 'Add the problem statement, have teammates fill in their skills, then click “Generate project plan”.' : 'The workspace owner will generate the plan once everyone has added their skills.'}
        </Card>
      )}
    </div>
  )
}
