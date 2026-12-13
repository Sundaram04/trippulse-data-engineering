import { lazy, Suspense, useMemo, type ReactNode } from 'react';
import { MapPin } from 'lucide-react';
import { weekdays, type Analytics } from '../data/analytics';
import { compactNumber, hourLabel, integer, money, monthLabel, percent } from '../data/display';
import { buildGeography, mapPickups, zoneMapName } from '../data/geography';
import type { Dashboard, ZoneBoundaries } from '../data/types';
import { ChartData, Panel } from './Ui';
import type { PlotOption } from './Plot';

const Plot = lazy(() => import('./Plot'));
const teal = '#0b8f87';
const slate = '#526677';
const palette = ['#00877e', '#325a7a', '#71cfc2', '#a47630', '#6e6a9c', '#a3bacb', '#bb6a7a'];
const axisLabel = { color: slate, fontSize: 11 };
const axisLine = { lineStyle: { color: '#dbe5ec' } };
const splitLine = { lineStyle: { color: '#e7eef3', type: 'dashed' as const } };
const tooltip = { trigger: 'axis' as const, renderMode: 'richText' as const, axisPointer: { type: 'line' as const } };

function line(categories: string[], data: number[], name: string, style: { color?: string; area?: boolean; currency?: boolean } = {}): PlotOption {
  const color = style.color ?? teal;
  return {
    color: [color],
    textStyle: { fontFamily: 'Segoe UI, system-ui, sans-serif' },
    grid: { top: 21, left: 14, right: 23, bottom: 16, outerBoundsMode: 'same' },
    tooltip: { ...tooltip, valueFormatter: (value) => style.currency ? money(Number(value)) : integer(Number(value)) },
    xAxis: { type: 'category', boundaryGap: categories.length < 3, data: categories, axisLabel: { ...axisLabel, hideOverlap: true }, axisTick: { show: false }, axisLine },
    yAxis: { type: 'value', minInterval: 1, axisLabel: { ...axisLabel, formatter: (value: number) => style.currency ? `$${compactNumber(value)}` : compactNumber(value) }, splitLine },
    series: [{
      type: 'line', name, data, smooth: true, lineStyle: { width: 3 }, symbolSize: data.length <= 8 ? 8 : 5,
      showSymbol: data.length <= 8, itemStyle: { borderWidth: 2, borderColor: '#fff' },
      areaStyle: style.area ? { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: `${color}50` }, { offset: 1, color: `${color}06` }] } } : undefined,
    }],
  };
}

function ChartPanel({ title, description, option, headers, rows, testId, className = '', boundaries, action }: {
  title: string;
  description: string;
  option: PlotOption;
  headers: string[];
  rows: ReactNode[][];
  testId?: string;
  className?: string;
  boundaries?: ZoneBoundaries;
  action?: ReactNode;
}) {
  return <Panel title={title} description={description} className={`chart-panel ${className}`} action={action}>
    <Suspense fallback={<div className="plot plot-loading">Loading chart…</div>}><Plot label={title} option={option} boundaries={boundaries} /></Suspense>
    <ChartData headers={headers} rows={rows} testId={testId} />
  </Panel>;
}

export function DemandCharts({ analytics, dashboard, boundaries }: { analytics: Analytics; dashboard: Dashboard; boundaries?: ZoneBoundaries }) {
  const monthNames = analytics.months.map((period) => monthLabel(period.month));
  const topZones = analytics.zones.slice(0, 10);
  const ranked = [...topZones].reverse();
  const hours = Array.from({ length: 24 }, (_, index) => hourLabel(index));
  const heatmap = analytics.heatmap.flatMap((values, day) => values.map((count, hour) => [hour, day, count]));
  const geography = useMemo(() => boundaries && buildGeography(boundaries, dashboard.zones), [boundaries, dashboard.zones]);
  const mapped = geography ? mapPickups(geography, analytics.zones) : undefined;
  const geographicMaximum = mapped?.regions[0]?.count ?? 1;
  const sharedZones = geography && [...geography.regions.values()]
    .filter((region) => region.zoneIds.length > 1)
    .map((region) => region.zoneIds.join('/')).join(', ');
  const mapDescription = [
    'NYC TLC pickup zones. Drag to pan and scroll or pinch to zoom.',
    sharedZones && `Shared boundaries combine TLC zone IDs ${sharedZones}.`,
    Boolean(mapped?.unmappedTrips) && `${integer(mapped?.unmappedTrips)} pickups have no published boundary.`,
  ].filter(Boolean).join(' ');
  const mapOption: PlotOption = {
    tooltip: {
      trigger: 'item', renderMode: 'richText',
      formatter: (item) => {
        const point = Array.isArray(item) ? item[0] : item;
        const region = geography?.regions.get(Number(point?.name));
        const ids = region && region.zoneIds.length > 1 ? `\nCombined TLC zones ${region.zoneIds.join(', ')}` : '';
        return `${region?.name ?? 'Taxi zone'}${ids}\n${integer(Number(point?.value) || 0)} pickups`;
      },
    },
    visualMap: { min: 0, max: geographicMaximum, left: 15, bottom: 10, calculable: false, inRange: { color: ['#e7f2f2', '#86cdbf', '#1e988d', '#06665f'] }, formatter: (value) => compactNumber(Number(value)) },
    series: [{
      type: 'map', map: zoneMapName, roam: true, scaleLimit: { min: 0.75, max: 12 }, projection: undefined,
      layoutCenter: ['52%', '49%'], layoutSize: '91%',
      itemStyle: { areaColor: '#edf3f6', borderColor: '#ffffff', borderWidth: 0.75 },
      emphasis: { label: { show: false }, itemStyle: { areaColor: '#69c7b8' } },
      data: mapped?.regions.map((region) => ({ name: String(region.id), value: region.count })) ?? [],
    }],
  };

  return <div className="charts-grid">
    <ChartPanel title="Monthly demand" description="Accepted Yellow Taxi pickups by dataset month." className="span-7" testId="monthly-demand-details"
      option={line(monthNames, analytics.months.map((period) => period.count), 'Pickups', { area: true })}
      action={<span className="chart-key"><i /> Pickups</span>}
      headers={['Month', 'Pickups']} rows={analytics.months.map((period) => [monthLabel(period.month), integer(period.count)])} />

    <ChartPanel title="Top pickup zones" description="Highest pickup counts in the current selection." className="span-5 chart-ranking"
      option={{
        grid: { top: 6, left: 112, right: 29, bottom: 15 },
        tooltip: { ...tooltip, axisPointer: { type: 'shadow' }, valueFormatter: (value) => integer(Number(value)) },
        xAxis: { type: 'value', minInterval: 1, axisLabel: { ...axisLabel, formatter: compactNumber }, splitLine },
        yAxis: { type: 'category', data: ranked.map((zone) => zone.name), axisLabel: { ...axisLabel, width: 97, overflow: 'truncate' }, axisTick: { show: false }, axisLine: { show: false } },
        series: [{ type: 'bar', name: 'Pickups', data: ranked.map((zone) => zone.count), barMaxWidth: 13, itemStyle: { color: teal, borderRadius: [0, 4, 4, 0] }, showBackground: true, backgroundStyle: { color: '#eef4f6', borderRadius: 4 } }],
      }} headers={['Pickup zone', 'Pickups']} rows={topZones.map((zone) => [zone.name, integer(zone.count)])} />

    <ChartPanel title="Hourly demand" description="Pickup activity by hour in New York local time." className="span-7"
      option={line(hours, analytics.hours, 'Pickups', { area: true })}
      headers={['Pickup hour', 'Pickups']} rows={analytics.hours.map((count, hour) => [hours[hour], integer(count)])} />

    <ChartPanel title="Payment distribution" description="Share of accepted trips by payment method." className="span-5 chart-donut"
      option={{ color: palette, tooltip: { trigger: 'item', renderMode: 'richText', valueFormatter: (value) => integer(Number(value)) },
        legend: { bottom: 0, left: 'center', icon: 'circle', textStyle: { color: slate, fontSize: 11 }, itemWidth: 8, itemHeight: 8 },
        series: [{ type: 'pie', name: 'Payment method', radius: ['49%', '72%'], center: ['50%', '45%'], avoidLabelOverlap: true,
          label: { show: false }, itemStyle: { borderColor: '#fff', borderWidth: 3, borderRadius: 4 },
          data: analytics.payments.map((payment) => ({ name: payment.name, value: payment.count })),
        }],
      }} headers={['Payment method', 'Trips', 'Share']} rows={analytics.payments.map((payment) => [payment.name, integer(payment.count), percent(payment.count * 100 / analytics.trips)])} />

    <ChartPanel title="Day-of-week heatmap" description="Find recurring pickup peaks by weekday and local hour." className="span-12 chart-heatmap"
      option={{
        grid: { left: 12, right: 18, top: 12, bottom: 40, outerBoundsMode: 'same' },
        tooltip: { position: 'top', renderMode: 'richText', formatter: (item) => {
          const point = Array.isArray(item) ? item[0] : item;
          const [hour, weekday, count] = point.value as [number, number, number];
          return `${weekdays[weekday]} ${hours[hour]}\n${integer(count)} pickups`;
        } },
        xAxis: { type: 'category', data: hours, axisLabel: { ...axisLabel, hideOverlap: true, interval: 2 }, axisTick: { show: false }, axisLine, splitArea: { show: true } },
        yAxis: { type: 'category', inverse: true, data: weekdays, axisLabel, axisTick: { show: false }, axisLine: { show: false }, splitArea: { show: true } },
        visualMap: { min: 0, max: Math.max(1, ...heatmap.map((cell) => cell[2])), orient: 'horizontal', left: 'center', bottom: 0, calculable: false, inRange: { color: ['#eaf4f4', '#a9dbd4', '#55b7aa', '#127f78', '#03534f'] }, formatter: (value) => compactNumber(Number(value)) },
        series: [{ type: 'heatmap', name: 'Pickups', data: heatmap, itemStyle: { borderWidth: 1, borderColor: '#fff', borderRadius: 2 } }],
      }} headers={['Day', ...hours]} rows={analytics.heatmap.map((values, day) => [weekdays[day], ...values.map(integer)])} />

    <ChartPanel title="Recorded fare trend" description="Sum of fare amounts in the accepted sample, in USD." className="span-5 chart-tall"
      option={line(monthNames, analytics.months.map((period) => period.fare), 'Recorded fare', { area: true, currency: true, color: '#386889' })}
      action={<span className="chart-key chart-key-blue"><i /> Fare amount</span>}
      headers={['Month', 'Recorded fare']} rows={analytics.months.map((period) => [monthLabel(period.month), money(period.fare)])} />

    {geography && mapped ? <ChartPanel title="Geographic pickup demand" description={mapDescription} className="span-7 chart-tall chart-map"
      option={mapOption} boundaries={geography.boundaries} headers={['Mapped pickup zone', 'TLC zone IDs', 'Pickups']}
      rows={mapped.regions.map((region) => [region.name, region.zoneIds.join(', '), integer(region.count)])} />
      : <Panel title="Geographic pickup demand" description="NYC TLC pickup zone boundaries." className="span-7 chart-tall">
        <div className="plot plot-loading"><MapPin aria-hidden="true" />Boundary data is unavailable.</div>
        <ChartData headers={['Pickup zone', 'Pickups']} rows={analytics.zones.map((zone) => [zone.name, integer(zone.count)])} />
      </Panel>}
  </div>;
}
