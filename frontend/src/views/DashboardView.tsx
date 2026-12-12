import { Activity, CalendarDays, CircleCheck, CircleSlash, Clock3, CopyMinus, Database, DollarSign, MapPinned, Route, ShieldCheck } from 'lucide-react';
import { useId, useMemo } from 'react';
import { DemandCharts } from '../components/DemandCharts';
import { DownloadLink, Metric, PageIntro } from '../components/Ui';
import { aggregate, emptyFilters, monthsIn, qualityRate, type Filters } from '../data/analytics';
import { hourLabel, integer, miles, minutes, money, monthLabel, percent } from '../data/display';
import type { Dashboard, ZoneBoundaries } from '../data/types';
import { snapshotPath } from '../data/useSnapshot';

const longWeekdays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
const localHours = Array.from({ length: 24 }, (_, hour) => ({ value: String(hour), label: hourLabel(hour) }));

function Filter({ label, value, emptyLabel, options, onChange }: {
  label: string; value: string; emptyLabel: string; options: { value: string; label: string }[]; onChange: (value: string) => void;
}) {
  const id = useId();
  return <div className="filter"><label htmlFor={id}>{label}</label><select id={id} value={value} onChange={(event) => onChange(event.target.value)}>
    <option value="">{emptyLabel}</option>{options.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
  </select></div>;
}

export const dashboardTitles = { overview: 'Executive dashboard', demand: 'Demand analytics' };

export function DashboardView({ dashboard, boundaries, demand, filters, setFilters }: {
  dashboard: Dashboard; boundaries?: ZoneBoundaries; demand: boolean; filters: Filters; setFilters: (filters: Filters) => void;
}) {
  const analytics = useMemo(() => aggregate(dashboard, demand ? filters : emptyFilters), [dashboard, demand, filters]);
  const months = useMemo(() => monthsIn(dashboard), [dashboard]);
  const boroughs = [...new Set(dashboard.zones.map((zone) => zone.borough))].sort();
  const zones = dashboard.zones.filter((zone) => !filters.borough || zone.borough === filters.borough).sort((a, b) => a.name.localeCompare(b.name));
  const { summary } = dashboard;
  const sampleRange = months.length > 1 ? `${monthLabel(months[0])} – ${monthLabel(months.at(-1)!)}` : months[0] ? monthLabel(months[0]) : 'Dataset period unavailable';
  const change = (key: keyof Filters, value: string) => {
    const next = { ...filters, [key]: value };
    if (key === 'borough' && value && !dashboard.zones.some((zone) => String(zone.id) === next.zone && zone.borough === value)) next.zone = '';
    setFilters(next);
  };

  return <>
    <PageIntro title={demand ? dashboardTitles.demand : dashboardTitles.overview} description={demand
      ? 'Explore pickup patterns across the sampled Yellow Taxi trips.'
      : 'Pickup demand, fare patterns and pipeline health for NYC Yellow Taxis.'}>
      <div className="period"><CalendarDays size={19} aria-hidden="true" /><div><span>Dataset period</span><strong>{sampleRange}</strong></div></div>
    </PageIntro>

    {demand ? <div className="filter-panel" aria-label="Demand filters">
      <div className="filter-caption"><h2>Filter demand</h2><button type="button" className="text-button" onClick={() => setFilters(emptyFilters)}>Reset filters</button></div>
      <div className="filter-grid">
        <Filter label="Month" value={filters.month} emptyLabel="All months" options={months.map((month) => ({ value: month, label: monthLabel(month) }))} onChange={(value) => change('month', value)} />
        <Filter label="Borough" value={filters.borough} emptyLabel="All boroughs" options={boroughs.map((borough) => ({ value: borough, label: borough }))} onChange={(value) => change('borough', value)} />
        <Filter label="Pickup zone" value={filters.zone} emptyLabel="All pickup zones" options={zones.map((zone) => ({ value: String(zone.id), label: zone.name }))} onChange={(value) => change('zone', value)} />
        <Filter label="Day of week" value={filters.weekday} emptyLabel="All weekdays" options={longWeekdays.map((label, day) => ({ value: String(day + 1), label }))} onChange={(value) => change('weekday', value)} />
        <Filter label="Hour" value={filters.hour} emptyLabel="All hours" options={localHours} onChange={(value) => change('hour', value)} />
      </div>
    </div> : <section className="snapshot-strip" aria-label="Pipeline totals">
      <Metric icon={Database} label="Total input records" value={integer(summary.input)} hint="Sampled TLC source rows" />
      <Metric icon={CircleCheck} label="Valid records" value={integer(summary.accepted)} hint="Accepted unique trips" tone="success-metric" testId="accepted-records" />
      <Metric icon={CircleSlash} label="Rejected records" value={integer(summary.rejected)} hint="Failed validation" />
      <Metric icon={CopyMinus} label="Duplicate records" value={integer(summary.duplicates)} hint="Removed by fingerprint" />
      <Metric icon={ShieldCheck} label="Data quality" value={percent(qualityRate(summary))} hint="Unique accepted / input" tone="success-metric" />
    </section>}

    <section className="metrics-grid" aria-label="Trip characteristics" aria-live={demand ? 'polite' : undefined}>
      {demand
        ? <Metric icon={Activity} label="Matching trips" value={integer(analytics.trips)} testId="filtered-trips" />
        : <Metric icon={CalendarDays} label="Monthly batches" value={integer(summary.months)} />}
      <Metric icon={Route} label="Avg. trip distance" value={miles(analytics.avgDistance)} />
      <Metric icon={Clock3} label="Avg. trip duration" value={minutes(analytics.avgDurationSeconds)} />
      <Metric icon={DollarSign} label="Avg. fare" value={money(analytics.avgFare)} />
      <Metric icon={Activity} label="Peak demand hour" value={hourLabel(analytics.peakHour)} hint="NYC local time" />
      <Metric icon={MapPinned} label="Busiest pickup zone" value={analytics.zones[0]?.name ?? '—'} tone="zone-metric" />
    </section>

    <section aria-labelledby="visuals-title" className="analytics-section">
      <div className="section-heading">
        <div><h2 id="visuals-title">Pickup and fare patterns</h2><p>Analysis of accepted trips in the sampled dataset.</p></div>
        {!demand && <DownloadLink href={snapshotPath}>Export data</DownloadLink>}
      </div>
      {demand && analytics.trips === 0 && <p className="advisory" role="status">No accepted trips match these filters. Change a filter or reset the selection.</p>}
      <DemandCharts analytics={analytics} dashboard={dashboard} boundaries={boundaries} />
    </section>
  </>;
}
