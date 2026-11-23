import { useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from '../lib/auth'
import { errMsg } from '../lib/api'
import { Alert, Button, Input } from '../components/ui'

const FEATURES = [
  ['🧭', 'Problem → blueprint', 'Agents extract requirements, an MVP and an architecture from your problem statement.'],
  ['👥', 'Right work, right people', 'Roles assigned from each member’s skills, with balanced daily tasks.'],
  ['🎓', 'A tutor for every role', 'RAG-powered mentors for frontend, backend, AI/ML and cloud.'],
  ['💬', 'Team chat with an AI teammate', 'Mention @ai for help, summaries and decision tracking.'],
]

export default function AuthPage() {
  const { user, authenticate } = useAuth()
  const navigate = useNavigate()
  const [mode, setMode] = useState('login')
  const [form, setForm] = useState({ name: '', email: '', password: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to="/" replace />

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await authenticate(mode, mode === 'login' ? { email: form.email, password: form.password } : form)
      navigate('/')
    } catch (err) {
      setError(errMsg(err))
    } finally {
      setBusy(false)
    }
  }
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <div className="hidden flex-col justify-between bg-gradient-to-br from-brand-700 via-brand-600 to-indigo-500 p-12 text-white lg:flex">
        <div className="text-xl font-bold">⚡ HackMate AI</div>
        <div>
          <h1 className="text-4xl font-bold leading-tight">From problem statement<br />to shipped project.</h1>
          <p className="mt-4 max-w-md text-brand-100">An AI-powered teammate that plans your hackathon, splits the work and mentors every member while you build.</p>
          <div className="mt-10 grid gap-5">
            {FEATURES.map(([icon, t, d]) => (
              <div key={t} className="flex gap-3">
                <div className="text-2xl">{icon}</div>
                <div><div className="font-semibold">{t}</div><div className="text-sm text-brand-100">{d}</div></div>
              </div>
            ))}
          </div>
        </div>
        <div className="text-xs text-brand-200">LangGraph multi-agent planning · FAISS RAG · Llama 3</div>
      </div>

      <div className="flex items-center justify-center p-6">
        <form onSubmit={submit} className="w-full max-w-sm space-y-4">
          <div className="mb-6 text-xl font-bold text-brand-600 lg:hidden">⚡ HackMate AI</div>
          <h2 className="text-2xl font-bold">{mode === 'login' ? 'Welcome back' : 'Create your account'}</h2>
          <p className="text-sm text-slate-500">{mode === 'login' ? 'Log in to your hackathon workspaces.' : 'Start planning your next hackathon in minutes.'}</p>
          <Alert>{error}</Alert>
          {mode === 'register' && <Input label="Name" value={form.name} onChange={set('name')} required autoFocus />}
          <Input label="Email" type="email" value={form.email} onChange={set('email')} required autoFocus={mode === 'login'} />
          <Input label="Password" type="password" value={form.password} onChange={set('password')} required minLength={6} />
          <Button type="submit" loading={busy} className="w-full">{mode === 'login' ? 'Log in' : 'Sign up'}</Button>
          <p className="text-center text-sm text-slate-500">
            {mode === 'login' ? 'New here? ' : 'Already have an account? '}
            <button type="button" className="font-medium text-brand-600 hover:underline"
              onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError('') }}>
              {mode === 'login' ? 'Create an account' : 'Log in'}
            </button>
          </p>
        </form>
      </div>
    </div>
  )
}
