import type { Dashboard, RecordCounts } from './types';

export type Filters = Record<'month' | 'borough' | 'zone' | 'weekday' | 'hour', string>;
export const emptyFilters: Filters = { month: '', borough: '', zone: '', weekday: '', hour: '' };
export const weekdays = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

export function monthsIn(dashboard: Dashboard) {
  return [...new Set([...dashboard.batches.map((batch) => batch.month), ...dashboard.cube.map(([month]) => month)])].sort();
}

export function qualityRate({ input, accepted }: Pick<RecordCounts, 'input' | 'accepted'>) {
  return input > 0 ? (100 * accepted) / input : null;
}

export function aggregate(dashboard: Dashboard, filters: Filters) {
  const months = new Map((filters.month ? [filters.month] : monthsIn(dashboard)).map((month) => [month, { month, count: 0, fare: 0 }]));
  const zonesById = new Map(dashboard.zones.map((zone) => [zone.id, zone]));
  const paymentsById = new Map(dashboard.payments.map((payment) => [payment.id, payment.name]));
  const zoneTotals = new Map<number, number>();
  const paymentTotals = new Map<number, number>();
  const hours = Array<number>(24).fill(0);
  const heatmap = Array.from({ length: 7 }, () => Array<number>(24).fill(0));
  const selectedZone = filters.zone ? Number(filters.zone) : null;
  const selectedWeekday = filters.weekday ? Number(filters.weekday) : null;
  const selectedHour = filters.hour ? Number(filters.hour) : null;
  let trips = 0;
  let distance = 0;
  let duration = 0;
  let fare = 0;
  let recordedTotal = 0;

  for (const [month, zoneId, weekday, hour, paymentId, count, distanceSum, durationSum, fareSum, totalSum] of dashboard.cube) {
    const period = months.get(month);
    if (!period || (selectedZone !== null && zoneId !== selectedZone)
      || (selectedWeekday !== null && weekday !== selectedWeekday) || (selectedHour !== null && hour !== selectedHour)
      || (filters.borough && zonesById.get(zoneId)?.borough !== filters.borough)) continue;

    trips += count;
    distance += distanceSum;
    duration += durationSum;
    fare += fareSum;
    recordedTotal += totalSum;
    period.count += count;
    period.fare += fareSum;
    hours[hour] += count;
    heatmap[weekday - 1][hour] += count;
    zoneTotals.set(zoneId, (zoneTotals.get(zoneId) ?? 0) + count);
    paymentTotals.set(paymentId, (paymentTotals.get(paymentId) ?? 0) + count);
  }

  return {
    trips,
    avgDistance: trips ? distance / trips : null,
    avgDurationSeconds: trips ? duration / trips : null,
    avgFare: trips ? fare / trips : null,
    totalFare: fare,
    recordedTotal,
    peakHour: trips ? hours.indexOf(Math.max(...hours)) : null,
    months: [...months.values()],
    hours,
    heatmap,
    zones: [...zoneTotals].map(([id, count]) => ({ id, name: zonesById.get(id)?.name ?? `Zone ${id}`, count }))
      .sort((left, right) => right.count - left.count || left.id - right.id),
    payments: [...paymentTotals].map(([id, count]) => ({ id, name: paymentsById.get(id) ?? `Payment ${id}`, count }))
      .sort((left, right) => right.count - left.count || left.id - right.id),
  };
}

export type Analytics = ReturnType<typeof aggregate>;
