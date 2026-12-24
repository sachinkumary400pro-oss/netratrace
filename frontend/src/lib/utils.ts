import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatINR(amount: number): string {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(amount || 0)
}

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return '—'
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  return d.toLocaleString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function formatBytes(bytes: number): string {
  if (!bytes) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return `${(bytes / Math.pow(k, i)).toFixed(i > 0 ? 1 : 0)} ${sizes[i]}`
}

export function riskColorClasses(level: string): string {
  switch ((level || '').toUpperCase()) {
    case 'CRITICAL':
      return 'bg-red-500/15 text-red-400 border-red-500/40'
    case 'HIGH':
      return 'bg-amber-500/15 text-amber-400 border-amber-500/40'
    case 'MEDIUM':
      return 'bg-sky-500/15 text-sky-400 border-sky-500/40'
    default:
      return 'bg-emerald-500/15 text-emerald-400 border-emerald-500/40'
  }
}

export function riskBarColor(level: string): string {
  switch ((level || '').toUpperCase()) {
    case 'CRITICAL':
      return 'bg-red-500'
    case 'HIGH':
      return 'bg-amber-500'
    case 'MEDIUM':
      return 'bg-sky-400'
    default:
      return 'bg-emerald-500'
  }
}
