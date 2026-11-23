import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

const cx = (...c) => c.filter(Boolean).join(' ')

export function Button({ variant = 'primary', size = 'md', loading, className, children, ...props }) {
  const styles = {
    primary: 'bg-brand-600 text-white hover:bg-brand-700 shadow-sm',
    secondary: 'bg-white text-slate-700 border border-slate-300 hover:bg-slate-50',
    ghost: 'text-slate-600 hover:bg-slate-100',
    danger: 'bg-white text-red-600 border border-red-200 hover:bg-red-50',
  }
  const sizes = { sm: 'px-2.5 py-1.5 text-xs', md: 'px-4 py-2 text-sm' }
  return (
    <button
      className={cx('inline-flex items-center justify-center gap-2 rounded-lg font-medium transition disabled:cursor-not-allowed disabled:opacity-50',
        styles[variant], sizes[size], className)}
      disabled={loading || props.disabled}
      {...props}
    >
      {loading && <Spinner className="h-4 w-4" />}
      {children}
    </button>
  )
}

export function Card({ className, children, ...props }) {
  return <div className={cx('rounded-xl border border-slate-200 bg-white shadow-sm', className)} {...props}>{children}</div>
}

export function CardHeader({ title, subtitle, action }) {
  return (
    <div className="flex items-start justify-between gap-4 border-b border-slate-100 px-5 py-4">
      <div>
        <h3 className="font-semibold text-ink">{title}</h3>
        {subtitle && <p className="mt-0.5 text-sm text-slate-500">{subtitle}</p>}
      </div>
      {action}
    </div>
  )
}

const BADGE = {
  slate: 'bg-slate-100 text-slate-700', brand: 'bg-brand-50 text-brand-700', green: 'bg-emerald-50 text-emerald-700',
  amber: 'bg-amber-50 text-amber-700', red: 'bg-red-50 text-red-700', blue: 'bg-sky-50 text-sky-700',
}
export function Badge({ color = 'slate', className, children }) {
  return <span className={cx('inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium', BADGE[color], className)}>{children}</span>
}

export function Spinner({ className = 'h-5 w-5' }) {
  return (
    <svg className={cx('animate-spin', className)} viewBox="0 0 24 24" fill="none">
      <circle cx="12" cy="12" r="10" stroke="currentColor" strokeOpacity=".25" strokeWidth="4" />
      <path d="M22 12a10 10 0 0 0-10-10" stroke="currentColor" strokeWidth="4" strokeLinecap="round" />
    </svg>
  )
}

export function Input({ label, className, ...props }) {
  return (
    <label className="block">
      {label && <span className="mb-1 block text-sm font-medium text-slate-700">{label}</span>}
      <input className={cx('w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100', className)} {...props} />
    </label>
  )
}

export function Textarea({ label, className, ...props }) {
  return (
    <label className="block">
      {label && <span className="mb-1 block text-sm font-medium text-slate-700">{label}</span>}
      <textarea className={cx('w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100', className)} {...props} />
    </label>
  )
}

export function Select({ label, children, className, ...props }) {
  return (
    <label className="block">
      {label && <span className="mb-1 block text-sm font-medium text-slate-700">{label}</span>}
      <select className={cx('w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-brand-500', className)} {...props}>
        {children}
      </select>
    </label>
  )
}

export function Alert({ kind = 'error', children }) {
  if (!children) return null
  const s = kind === 'error' ? 'border-red-200 bg-red-50 text-red-700' : kind === 'info' ? 'border-sky-200 bg-sky-50 text-sky-800' : 'border-amber-200 bg-amber-50 text-amber-800'
  return <div className={cx('rounded-lg border px-3 py-2 text-sm', s)}>{children}</div>
}

export function Empty({ icon = '✨', title, children }) {
  return (
    <div className="flex flex-col items-center justify-center px-6 py-14 text-center">
      <div className="text-4xl">{icon}</div>
      <h3 className="mt-3 font-semibold text-ink">{title}</h3>
      {children && <div className="mt-1 max-w-md text-sm text-slate-500">{children}</div>}
    </div>
  )
}

export function Markdown({ children, invert }) {
  return (
    <div className={cx('md', invert && 'md-invert')}>
      <ReactMarkdown remarkPlugins={[remarkGfm]}>{children || ''}</ReactMarkdown>
    </div>
  )
}

export function ProgressBar({ value, className, color = 'bg-brand-600' }) {
  return (
    <div className={cx('h-2 w-full overflow-hidden rounded-full bg-slate-100', className)}>
      <div className={cx('h-full rounded-full transition-all', color)} style={{ width: `${Math.min(100, Math.max(0, value))}%` }} />
    </div>
  )
}

export const TRACK = {
  frontend: { label: 'Frontend', color: 'blue', icon: '🎨' },
  backend: { label: 'Backend', color: 'green', icon: '🛠️' },
  ai: { label: 'AI/ML', color: 'brand', icon: '🧠' },
  cloud: { label: 'Cloud', color: 'amber', icon: '☁️' },
}

export const STATUS = {
  todo: { label: 'To do', color: 'slate' },
  in_progress: { label: 'In progress', color: 'blue' },
  done: { label: 'Done', color: 'green' },
  blocked: { label: 'Blocked', color: 'red' },
}

export const PRIORITY = { high: 'red', medium: 'amber', low: 'slate' }

export function Avatar({ name = '?', size = 'h-8 w-8 text-xs' }) {
  const hue = [...name].reduce((a, c) => a + c.charCodeAt(0), 0) % 360
  return (
    <span className={cx('inline-flex shrink-0 items-center justify-center rounded-full font-semibold text-white', size)}
      style={{ background: `hsl(${hue} 55% 50%)` }} title={name}>
      {name.split(' ').map((p) => p[0]).slice(0, 2).join('').toUpperCase()}
    </span>
  )
}
