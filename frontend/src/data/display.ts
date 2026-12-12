const number = new Intl.NumberFormat('en-US');
const compact = new Intl.NumberFormat('en-US', { notation: 'compact', maximumFractionDigits: 1 });
const currency = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' });
const month = new Intl.DateTimeFormat('en-US', { month: 'short', year: 'numeric', timeZone: 'UTC' });
const day = new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric', year: 'numeric', timeZone: 'UTC' });
const timestamp = new Intl.DateTimeFormat('en-GB', { dateStyle: 'medium', timeStyle: 'short', timeZone: 'UTC' });

export const integer = (value: number | null | undefined) => value == null ? '—' : number.format(value);
export const compactNumber = (value: number) => compact.format(value);
export const money = (value: number | null | undefined) => value == null ? '—' : currency.format(value);
export const percent = (value: number | null | undefined) => value == null ? '—' : `${value.toFixed(1)}%`;
export const miles = (value: number | null) => value == null ? '—' : `${value.toFixed(2)} mi`;
export const minutes = (seconds: number | null) => seconds == null ? '—' : `${(seconds / 60).toFixed(1)} min`;
export const monthLabel = (value: string) => /^\d{4}-\d{2}$/.test(value) ? month.format(new Date(`${value}-01T00:00:00Z`)) : value;
export const hourLabel = (hour: number | null) => hour == null ? '—' : `${hour.toString().padStart(2, '0')}:00`;
export const dateLabel = (value?: string | null) => value && !Number.isNaN(Date.parse(value)) ? day.format(new Date(value)) : '—';
export const timeLabel = (value?: string | null) => value && !Number.isNaN(Date.parse(value)) ? `${timestamp.format(new Date(value))} UTC` : '—';
export const durationLabel = (seconds?: number | null) => seconds == null ? '—' : seconds < 60 ? `${seconds.toFixed(1)} s` : `${(seconds / 60).toFixed(1)} min`;

export function readableKey(value: string) {
  return value.replace(/([a-z])([A-Z])/g, '$1 $2').replace(/[_-]/g, ' ').replace(/^./, (letter) => letter.toUpperCase());
}
