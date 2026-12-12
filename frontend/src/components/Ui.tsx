import { ArrowUpRight, Check, Clipboard, Database, Download, type LucideIcon } from 'lucide-react';
import { useState, type ReactNode } from 'react';
import { readableKey } from '../data/display';

export const tlcSource = 'https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page';

export function PageIntro({ title, description, children }: { title: string; description: string; children?: ReactNode }) {
  return <header className="page-intro">
    <div><h1>{title}</h1><p>{description}</p></div>
    {children && <div className="page-intro-action">{children}</div>}
  </header>;
}

export function Panel({ title, description, children, action, className = '' }: { title: string; description?: string; children: ReactNode; action?: ReactNode; className?: string }) {
  return <section className={`panel ${className}`}>
    <div className="panel-header"><div><h2>{title}</h2>{description && <p>{description}</p>}</div>{action}</div>
    {children}
  </section>;
}

export function Metric({ label, value, hint, icon: Icon, tone, testId }: { label: string; value: ReactNode; hint?: string; icon?: LucideIcon; tone?: string; testId?: string }) {
  return <div className={`metric ${tone ?? ''}`}>
    <div className="metric-label">{Icon && <span className="metric-icon"><Icon size={16} aria-hidden="true" /></span>}{label}</div>
    <div className="metric-value" data-testid={testId}>{value}</div>
    {hint && <div className="metric-hint">{hint}</div>}
  </div>;
}

export function Empty({ title, children }: { title: string; children: ReactNode }) {
  return <div className="empty-state"><Database aria-hidden="true" size={26} /><h2>{title}</h2><div>{children}</div></div>;
}

export function DataTable({ headers, rows, emptyMessage = 'No rows to display.' }: { headers: string[]; rows: ReactNode[][]; emptyMessage?: string }) {
  if (!rows.length) return <p className="empty-note">{emptyMessage}</p>;
  return <div className="table-scroll" tabIndex={0} aria-label="Scrollable data table" role="region"><table>
    <thead><tr>{headers.map((heading) => <th key={heading} scope="col">{heading}</th>)}</tr></thead>
    <tbody>{rows.map((row, index) => <tr key={index}>{row.map((cell, column) => <td key={column}>{cell}</td>)}</tr>)}</tbody>
  </table></div>;
}

export function ResultTable({ rows }: { rows: readonly Record<string, unknown>[] }) {
  const columns = [...new Set(rows.flatMap((row) => Object.keys(row)))];
  return <DataTable headers={columns.map(readableKey)} rows={rows.map((row) => columns.map((key) => {
    const value = row[key];
    if (value == null) return '—';
    if (typeof value === 'object') return JSON.stringify(value);
    return String(value);
  }))} />;
}

export function ChartData({ headers, rows, testId }: { headers: string[]; rows: ReactNode[][]; testId?: string }) {
  return <details className="chart-data" data-testid={testId}>
    <summary>View data</summary><DataTable headers={headers} rows={rows} />
  </details>;
}

export function CopyButton({ value, label }: { value: string; label: string }) {
  const [status, setStatus] = useState<'ready' | 'copied' | 'blocked'>('ready');
  async function copy() {
    try {
      await navigator.clipboard.writeText(value);
      setStatus('copied');
    } catch {
      setStatus('blocked');
    }
  }
  return <button type="button" className="button secondary" onClick={copy} aria-live="polite">
    {status === 'copied' ? <Check size={15} aria-hidden="true" /> : <Clipboard size={15} aria-hidden="true" />}
    {status === 'copied' ? 'Copied' : status === 'blocked' ? 'Copy unavailable' : label}
  </button>;
}

export function ExternalLink({ href, children, className = 'button secondary' }: { href: string; children: ReactNode; className?: string }) {
  return <a className={className} href={href} target="_blank" rel="noreferrer">{children}<ArrowUpRight size={15} aria-hidden="true" /></a>;
}

export function DownloadLink({ href, children }: { href: string; children: ReactNode }) {
  return <a className="button secondary" href={href} download><Download size={16} aria-hidden="true" />{children}</a>;
}

export function Status({ value }: { value: string }) {
  const ok = ['success', 'succeeded', 'completed', 'passed'].includes(value.toLowerCase());
  return <span className={`status ${ok ? 'success' : 'neutral'}`}><i aria-hidden="true" />{readableKey(value)}</span>;
}
