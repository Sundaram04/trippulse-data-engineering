import { describe, expect, it } from 'vitest';
import { aggregate, emptyFilters, qualityRate } from '../../src/data/analytics';
import { dashboard } from '../fixture';

describe('dashboard analytics', () => {
  it('weights distance, duration and fare by trip count across cube cells', () => {
    const result = aggregate(dashboard, emptyFilters);
    expect(result.trips).toBe(20);
    expect(result.avgDistance).toBe(4.55);
    expect(result.avgDurationSeconds).toBe(450);
    expect(result.avgFare).toBe(9.65);
    expect(result.peakHour).toBe(17);
    expect(result.zones[0]).toMatchObject({ id: 132, count: 13 });
    expect(result.months.map((item) => item.count)).toEqual([14, 6]);
    expect(result.months.map((item) => item.fare)).toEqual([156, 37]);
    expect(result.payments.map((item) => item.count)).toEqual([13, 7]);
  });

  it('intersects every selected dimension and retains comparable time buckets', () => {
    const result = aggregate(dashboard, { month: '2024-01', borough: 'Queens', zone: '132', weekday: '2', hour: '17' });
    expect(result.trips).toBe(9);
    expect(result.hours[17]).toBe(9);
    expect(result.heatmap[1][17]).toBe(9);
    expect(result.months).toEqual([{ month: '2024-01', count: 9, fare: 108 }]);
    expect(result.zones).toEqual([{ id: 132, name: 'JFK Airport', count: 9 }]);
  });

  it('returns no trip average or peak for an empty filter intersection', () => {
    const result = aggregate(dashboard, { ...emptyFilters, borough: 'Manhattan', zone: '132' });
    expect(result.trips).toBe(0);
    expect(result.avgDistance).toBeNull();
    expect(result.peakHour).toBeNull();
    expect(result.zones).toEqual([]);
    expect(result.hours).toEqual(Array(24).fill(0));
  });

  it('uses sampled input as the denominator for accepted data quality', () => {
    expect(qualityRate({ input: 24, accepted: 20 })).toBeCloseTo(83.33333);
    expect(qualityRate({ input: 0, accepted: 0 })).toBeNull();
  });
});
