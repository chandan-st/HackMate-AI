import { useCallback, useEffect, useState } from 'react'
import { Link, NavLink, Navigate, Route, Routes, useParams } from 'react-router-dom'
import { api, errMsg } from '../lib/api'
import { useAuth } from '../lib/auth'
import { Alert, Avatar, Badge, Spinner } from '../components/ui'
import OverviewTab from '../components/OverviewTab'
import TeamTab from '../components/TeamTab'
import TasksTab from '../components/TasksTab'
import TutorTab from '../components/TutorTab'
import ChatTab from '../components/ChatTab'
import ProgressTab from '../components/ProgressTab'
import KnowledgeTab from '../components/KnowledgeTab'

const NAV = [
  ['', '🧭', 'Overview'],
  ['team', '👥', 'Team & roles'],
  ['tasks', '✅', 'Tasks'],
  ['tutor', '🎓', 'AI tutor'],
  ['chat', '💬', 'Team chat'],
  ['progress', '📈', 'Progress'],
  ['knowledge', '📚', 'Knowledge base'],
]

export default function WorkspacePage() {
  const { id } = useParams()
  const { user, logout } = useAuth()
  const [ws, setWs] = useState(null)
  const [error, setError] = useState('')

  const reload = useCallback(() => api.get(`/workspaces/${id}`).then((r) => setWs(r.data)).catch((e) => setError(errMsg(e))), [id])
  useEffect(() => { reload() }, [reload])

  if (error) return <div className="mx-auto max-w-lg p-10"><Alert>{error}</Alert><Link to="/" className="mt-4 block text-sm text-brand-600">← Back to workspaces</Link></div>
  if (!ws) return <div className="flex h-screen items-center justify-center text-brand-600"><Spinner className="h-8 w-8" /></div>

  const me = ws.members.find((m) => m.user_id === user.id)
  const isOwner = ws.owner_id === user.id
  const ctx = { ws, setWs, reload, me, isOwner, user }

  return (
    <div className="flex min-h-screen flex-col md:flex-row">
      <aside className="border-b border-slate-200 bg-white md:sticky md:top-0 md:h-screen md:w-60 md:shrink-0 md:border-r md:border-b-0">
        <div className="flex items-center justify-between px-4 py-4">
          <Link to="/" className="text-lg font-bold text-brand-600">⚡ HackMate</Link>
        </div>
        <div className="px-4 pb-3">
          <div className="truncate font-semibold" title={ws.name}>{ws.name}</div>
          <div className="mt-1 flex flex-wrap gap-1.5">
            <Badge color="brand">Day {ws.current_day}/{ws.hackathon_days}</Badge>
            {!ws.llm_enabled && <Badge color="amber" title="Set LLM_API_KEY in backend/.env">Offline AI</Badge>}
          </div>
        </div>
        <nav className="flex gap-1 overflow-x-auto px-2 pb-2 md:flex-col md:overflow-visible">
          {NAV.map(([path, icon, label]) => (
            <NavLink key={path} end={path === ''} to={path ? `/w/${id}/${path}` : `/w/${id}`}
              className={({ isActive }) => `flex shrink-0 items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition ${isActive ? 'bg-brand-50 text-brand-700' : 'text-slate-600 hover:bg-slate-50'}`}>
              <span>{icon}</span>{label}
            </NavLink>
          ))}
        </nav>
        <div className="hidden border-t border-slate-100 p-4 md:absolute md:bottom-0 md:block md:w-60">
          <div className="flex items-center gap-2">
            <Avatar name={user.name} />
            <div className="min-w-0 flex-1">
              <div className="truncate text-sm font-medium">{user.name}</div>
              <div className="truncate text-xs text-slate-500">{me?.role || 'Role not assigned'}</div>
            </div>
            <button onClick={logout} className="text-xs text-slate-400 hover:text-slate-700">Log out</button>
          </div>
        </div>
      </aside>

      <main className="min-w-0 flex-1 p-4 md:p-8">
        <Routes>
          <Route index element={<OverviewTab {...ctx} />} />
          <Route path="team" element={<TeamTab {...ctx} />} />
          <Route path="tasks" element={<TasksTab {...ctx} />} />
          <Route path="tutor" element={<TutorTab {...ctx} />} />
          <Route path="chat" element={<ChatTab {...ctx} />} />
          <Route path="progress" element={<ProgressTab {...ctx} />} />
          <Route path="knowledge" element={<KnowledgeTab {...ctx} />} />
          <Route path="*" element={<Navigate to={`/w/${id}`} replace />} />
        </Routes>
      </main>
    </div>
  )
}
