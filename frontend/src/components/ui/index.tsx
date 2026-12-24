import React from 'react'
import { cn } from '@/lib/utils'

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'outline' | 'danger' | 'ghost'
  size?: 'sm' | 'md' | 'lg' | 'icon'
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = 'primary', size = 'md', ...props }, ref) => {
    const variants: Record<string, string> = {
      primary:
        'bg-cyber-accent hover:bg-blue-500 text-white border border-blue-400/30 shadow-md shadow-blue-900/30',
      secondary:
        'bg-navy-700 hover:bg-navy-600 text-slate-100 border border-slate-600/40',
      outline:
        'bg-transparent hover:bg-navy-800 text-slate-200 border border-navy-600 hover:border-cyber-blue/50',
      danger:
        'bg-red-600/90 hover:bg-red-500 text-white border border-red-400/30',
      ghost:
        'bg-transparent hover:bg-navy-800/80 text-slate-300 hover:text-white border border-transparent',
    }
    const sizes: Record<string, string> = {
      sm: 'px-2.5 py-1.5 text-xs rounded-md',
      md: 'px-3.5 py-2 text-sm rounded-lg',
      lg: 'px-5 py-2.5 text-sm font-semibold rounded-lg',
      icon: 'p-2 rounded-lg',
    }
    return (
      <button
        ref={ref}
        className={cn(
          'inline-flex items-center justify-center gap-2 font-medium transition-all duration-150 disabled:opacity-50 disabled:cursor-not-allowed focus:outline-none focus:ring-2 focus:ring-cyber-blue/40',
          variants[variant],
          sizes[size],
          className
        )}
        {...props}
      />
    )
  }
)
Button.displayName = 'Button'

export function Card({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn('glass-panel rounded-xl', className)} {...props} />
}

export function CardHeader({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn('px-5 py-4 border-b border-navy-700/70', className)} {...props} />
}

export function CardTitle({ className, ...props }: React.HTMLAttributes<HTMLHeadingElement>) {
  return <h3 className={cn('text-sm font-semibold tracking-wide text-slate-100', className)} {...props} />
}

export function CardContent({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return <div className={cn('p-5', className)} {...props} />
}

export function Badge({
  className,
  variant = 'default',
  ...props
}: React.HTMLAttributes<HTMLSpanElement> & {
  variant?: 'default' | 'blue' | 'red' | 'amber' | 'emerald' | 'violet' | 'outline'
}) {
  const map: Record<string, string> = {
    default: 'bg-navy-700/80 text-slate-200 border-slate-600/40',
    blue: 'bg-sky-500/15 text-sky-300 border-sky-500/35',
    red: 'bg-red-500/15 text-red-300 border-red-500/40',
    amber: 'bg-amber-500/15 text-amber-300 border-amber-500/40',
    emerald: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40',
    violet: 'bg-violet-500/15 text-violet-300 border-violet-500/40',
    outline: 'bg-transparent text-slate-300 border-navy-600',
  }
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 px-2 py-0.5 text-[11px] font-medium rounded-full border whitespace-nowrap',
        map[variant],
        className
      )}
      {...props}
    />
  )
}

export const Input = React.forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(
  ({ className, ...props }, ref) => (
    <input
      ref={ref}
      className={cn(
        'w-full rounded-lg bg-navy-950/80 border border-navy-600/80 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-500 focus:outline-none focus:border-cyber-blue/70 focus:ring-1 focus:ring-cyber-blue/40 transition-colors',
        className
      )}
      {...props}
    />
  )
)
Input.displayName = 'Input'

export const Textarea = React.forwardRef<HTMLTextAreaElement, React.TextareaHTMLAttributes<HTMLTextAreaElement>>(
  ({ className, ...props }, ref) => (
    <textarea
      ref={ref}
      className={cn(
        'w-full rounded-lg bg-navy-950/80 border border-navy-600/80 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-500 focus:outline-none focus:border-cyber-blue/70 focus:ring-1 focus:ring-cyber-blue/40 transition-colors',
        className
      )}
      {...props}
    />
  )
)
Textarea.displayName = 'Textarea'

export const Select = React.forwardRef<HTMLSelectElement, React.SelectHTMLAttributes<HTMLSelectElement>>(
  ({ className, children, ...props }, ref) => (
    <select
      ref={ref}
      className={cn(
        'w-full rounded-lg bg-navy-950/90 border border-navy-600/80 px-3 py-2 text-sm text-slate-100 focus:outline-none focus:border-cyber-blue/70 focus:ring-1 focus:ring-cyber-blue/40 transition-colors',
        className
      )}
      {...props}
    >
      {children}
    </select>
  )
)
Select.displayName = 'Select'

export function Label({ className, ...props }: React.LabelHTMLAttributes<HTMLLabelElement>) {
  return <label className={cn('block text-xs font-medium text-slate-300 mb-1.5', className)} {...props} />
}

export function Progress({ value, className }: { value: number; className?: string }) {
  const clamped = Math.max(0, Math.min(100, value || 0))
  return (
    <div className={cn('h-2 w-full rounded-full bg-navy-950 border border-navy-700 overflow-hidden', className)}>
      <div
        className="h-full bg-gradient-to-r from-cyber-accent to-cyber-cyan transition-all duration-500"
        style={{ width: `${clamped}%` }}
      />
    </div>
  )
}

export function Modal({
  open,
  onClose,
  title,
  children,
  wide,
}: {
  open: boolean
  onClose: () => void
  title: string
  children: React.ReactNode
  wide?: boolean
}) {
  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/70 backdrop-blur-sm" onClick={onClose} />
      <div
        className={cn(
          'relative z-10 w-full max-h-[90vh] flex flex-col glass-panel rounded-2xl border border-cyber-blue/25 overflow-hidden',
          wide ? 'max-w-4xl' : 'max-w-xl'
        )}
      >
        <div className="flex items-center justify-between px-5 py-4 border-b border-navy-700 bg-navy-900/80">
          <h2 className="text-base font-semibold text-white">{title}</h2>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-white px-2 py-1 rounded-md hover:bg-navy-700 text-sm"
            aria-label="Close modal"
          >
            ✕
          </button>
        </div>
        <div className="p-5 overflow-y-auto">{children}</div>
      </div>
    </div>
  )
}
