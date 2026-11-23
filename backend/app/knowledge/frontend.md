# Frontend Guide: React + Vite + Tailwind

## Project setup with Vite
Create a project with `npm create vite@latest my-app -- --template react`, then `cd my-app && npm install && npm run dev`.
Vite serves the app on http://localhost:5173 with instant hot module reload. Environment variables exposed to the browser must start with `VITE_`, e.g. `VITE_API_URL`, and are read with `import.meta.env.VITE_API_URL`.

## Tailwind CSS setup (v4)
Install with `npm install tailwindcss @tailwindcss/vite`. Add the plugin in vite.config.js: `import tailwindcss from '@tailwindcss/vite'` and `plugins: [react(), tailwindcss()]`. In src/index.css add `@import "tailwindcss";`. Use utility classes such as `flex items-center gap-2 p-4 rounded-lg bg-white shadow`.

## Components and props
A React component is a function that returns JSX: `function TaskCard({ title, done }) { return <div className="p-3 border rounded">{title}{done && ' ✓'}</div> }`. Keep components small, pass data down via props and lift shared state up to the closest common parent.

## State with useState and side effects with useEffect
`const [tasks, setTasks] = useState([])` stores local state. Fetch data in `useEffect(() => { api.get('/tasks').then(r => setTasks(r.data)) }, [])`. The dependency array controls when the effect re-runs; an empty array means once after first render. Never mutate state directly; use `setTasks(prev => [...prev, newTask])`.

## Calling a REST API with Axios
Create one instance: `const api = axios.create({ baseURL: import.meta.env.VITE_API_URL })`. Add the JWT with an interceptor that sets `cfg.headers.Authorization = 'Bearer ' + token` for every request. Always handle three UI states: loading, error and success. Wrap calls in try/catch and show `err.response?.data?.detail`.

## Routing with React Router
`npm install react-router-dom`. Wrap the app in `<BrowserRouter>` and declare `<Routes><Route path="/" element={<Home/>}/><Route path="/projects/:id" element={<Project/>}/></Routes>`. Read params with `const { id } = useParams()` and navigate with `const navigate = useNavigate(); navigate('/login')`. Protect pages by redirecting to /login when no token exists.

## Forms
Use controlled inputs: `<input value={email} onChange={e => setEmail(e.target.value)} />`. Handle submit with `onSubmit={e => { e.preventDefault(); ... }}`. Disable the submit button while a request is pending to avoid double submissions.

## Real-time updates with WebSockets
`const ws = new WebSocket('ws://localhost:8000/api/chat/ws?token=...')`; `ws.onmessage = e => setMessages(m => [...m, JSON.parse(e.data)])`; send with `ws.send(JSON.stringify({ content }))`. Open it in useEffect and close it in the cleanup function to avoid duplicate connections.

## Common frontend bugs
- CORS error: the backend must allow your origin (FastAPI CORSMiddleware with allow_origins=["http://localhost:5173"]).
- "Cannot read properties of undefined": data has not loaded yet; render a loading state or use optional chaining `data?.items`.
- Infinite re-render: calling setState directly in the component body or a missing dependency array in useEffect.
- Keys warning: give list items a stable unique `key` such as an id, not the array index.

## UI/UX tips for hackathon demos
Use a consistent spacing scale, one primary colour, clear empty states and loading skeletons. Put the key "wow" feature on the first screen. Make it responsive with Tailwind breakpoints `sm: md: lg:`.
