import { BarChart, HeatmapChart, LineChart, MapChart, PieChart } from 'echarts/charts';
import { GridComponent, LegendComponent, TooltipComponent, VisualMapComponent } from 'echarts/components';
import * as echarts from 'echarts/core';
import type { ComposeOption, ECharts } from 'echarts/core';
import type { BarSeriesOption, HeatmapSeriesOption, LineSeriesOption, MapSeriesOption, PieSeriesOption } from 'echarts/charts';
import type { GridComponentOption, LegendComponentOption, TooltipComponentOption, VisualMapComponentOption } from 'echarts/components';
import { CanvasRenderer } from 'echarts/renderers';
import { useEffect, useRef } from 'react';
import type { ZoneBoundaries } from '../data/types';

echarts.use([BarChart, HeatmapChart, LineChart, MapChart, PieChart, GridComponent, LegendComponent, TooltipComponent, VisualMapComponent, CanvasRenderer]);

export type PlotOption = ComposeOption<
  BarSeriesOption | HeatmapSeriesOption | LineSeriesOption | MapSeriesOption | PieSeriesOption
  | GridComponentOption | LegendComponentOption | TooltipComponentOption | VisualMapComponentOption
>;

export const zoneMapName = 'nyc-tlc-zones';

export function zoneId(properties: Record<string, unknown>) {
  return Number(properties.LocationID ?? properties.location_id ?? properties.locationId ?? properties.locationid ?? properties.id);
}

export default function Plot({ label, option, boundaries, className = '' }: { label: string; option: PlotOption; boundaries?: ZoneBoundaries; className?: string }) {
  const element = useRef<HTMLDivElement>(null);
  const chart = useRef<ECharts>(null);

  useEffect(() => {
    if (!element.current) return;
    const instance = echarts.init(element.current, null, { renderer: 'canvas' });
    chart.current = instance;
    const observer = new ResizeObserver(() => instance.resize());
    observer.observe(element.current);
    return () => { observer.disconnect(); instance.dispose(); chart.current = null; };
  }, []);

  useEffect(() => {
    if (boundaries) {
      const collection = {
        ...boundaries,
        features: boundaries.features.map((feature) => ({
          ...feature, properties: { ...feature.properties, name: String(zoneId(feature.properties)) },
        })),
      };
      echarts.registerMap(zoneMapName, collection as Parameters<typeof echarts.registerMap>[1]);
    }
    chart.current?.setOption({ ...option, animation: !matchMedia('(prefers-reduced-motion: reduce)').matches }, { notMerge: true });
  }, [boundaries, option]);

  return <div ref={element} className={`plot ${className}`} role="img" aria-label={`${label} chart`} />;
}
