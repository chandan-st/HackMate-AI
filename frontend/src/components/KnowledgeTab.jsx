import { useEffect, useState } from 'react'
import { api, errMsg } from '../lib/api'
import { Alert, Badge, Button, Card, CardHeader, Empty, Select, TRACK } from './ui'

export default function KnowledgeTab({ ws, me }) {
  const [docs, setDocs] = useState([])
  const [file, setFile] = useState(null)
  const [track, setTrack] = useState(me?.track || 'general')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [inputKey, setInputKey] = useState(0)

  useEffect(() => {
    api.get(`/workspaces/${ws.id}/documents`).then((r) => setDocs(r.data)).catch((e) => setError(errMsg(e)))
  }, [ws.id])

  const upload = async (e) => {
    e.preventDefault()
    if (!file) return
    setBusy(true); setError('')
    const body = new FormData()
    body.append('file', file)
    body.append('track', track)
    try {
      const { data } = await api.post(`/workspaces/${ws.id}/documents`, body)
      setDocs((d) => [data, ...d]); setFile(null); setInputKey((k) => k + 1)
    } catch (err) { setError(errMsg(err)) } finally { setBusy(false) }
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Knowledge base</h1>
        <p className="text-sm text-slate-500">
          Upload documentation, tutorials and API references. They are chunked, embedded and indexed in FAISS so the AI tutors
          and the chat assistant can answer from them (Retrieval-Augmented Generation).
        </p>
      </div>
      <Alert>{error}</Alert>

      <Card>
        <CardHeader title="Add a document" subtitle="PDF, Markdown or plain text, up to 15 MB. Tag it with a track so the right tutor uses it." />
        <form onSubmit={upload} className="flex flex-col gap-3 p-5 sm:flex-row sm:items-end">
          <label className="flex-1">
            <span className="mb-1 block text-sm font-medium text-slate-700">File</span>
            <input key={inputKey} type="file" accept=".pdf,.txt,.md,.markdown,.rst" onChange={(e) => setFile(e.target.files[0])}
              className="block w-full text-sm file:mr-3 file:rounded-lg file:border-0 file:bg-brand-50 file:px-3 file:py-2 file:text-sm file:font-medium file:text-brand-700 hover:file:bg-brand-100" />
          </label>
          <div className="sm:w-44">
            <Select label="Track" value={track} onChange={(e) => setTrack(e.target.value)}>
              <option value="general">General (all tutors)</option>
              {Object.entries(TRACK).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}
            </Select>
          </div>
          <Button type="submit" disabled={!file} loading={busy}>Upload & index</Button>
        </form>
      </Card>

      <Card>
        <CardHeader title="Indexed documents" subtitle="Built-in guides for each track are always available too." />
        {docs.length === 0 ? <Empty icon="📚" title="No uploaded documents yet">Try the official docs of a library you’re using, saved as PDF.</Empty> : (
          <div className="divide-y divide-slate-100">
            {docs.map((d) => (
              <div key={d.id} className="flex items-center gap-3 px-5 py-3">
                <span className="text-xl">{d.filename.toLowerCase().endsWith('.pdf') ? '📕' : '📄'}</span>
                <div className="min-w-0 flex-1">
                  <div className="truncate text-sm font-medium">{d.filename}</div>
                  <div className="text-xs text-slate-500">{d.chunk_count} chunks · {new Date(d.created_at).toLocaleString()}</div>
                </div>
                <Badge color={TRACK[d.track]?.color || 'slate'}>{TRACK[d.track]?.label || 'General'}</Badge>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  )
}
