import { expect, it } from 'vitest';
import { buildGeography, mapPickups } from '../../src/data/geography';
import type { TripZone, ZoneBoundaries } from '../../src/data/types';

const islands = "Governor's Island/Ellis Island/Liberty Island";
const zones: TripZone[] = [
  { id: 56, name: 'Corona', borough: 'Queens' },
  { id: 57, name: 'Corona', borough: 'Queens' },
  { id: 103, name: islands, borough: 'Manhattan' },
  { id: 104, name: islands, borough: 'Manhattan' },
  { id: 105, name: islands, borough: 'Manhattan' },
  { id: 264, name: 'Unknown', borough: 'Unknown' },
];

function feature(id: number, zone: string, borough: string, x: number): ZoneBoundaries['features'][number] {
  return { type: 'Feature', properties: { LocationID: id, name: String(id), zone, borough },
    geometry: { type: 'MultiPolygon', coordinates: [[[[x, 0], [x + 1, 0], [x, 1], [x, 0]]]] },
  };
}

const boundaries: ZoneBoundaries = { type: 'FeatureCollection', features: [
  feature(56, 'Corona', 'Queens', 0), feature(56, 'Corona', 'Queens', 2),
  feature(103, islands, 'Manhattan', 4), feature(103, islands, 'Manhattan', 6), feature(103, islands, 'Manhattan', 8),
] };

it('merges published polygons and shows each filtered group total only once', () => {
  const geography = buildGeography(boundaries, zones);
  expect(geography.boundaries.features.map((item) => [item.properties.name, (item.geometry.coordinates as unknown[]).length]))
    .toEqual([['56', 2], ['103', 3]]);
  const result = mapPickups(geography, [
    { id: 56, count: 5 }, { id: 57, count: 7 }, { id: 104, count: 2 }, { id: 105, count: 4 }, { id: 264, count: 3 },
  ]);
  expect(result).toEqual({
    regions: [
      { id: 56, name: 'Corona', zoneIds: [56, 57], count: 12 },
      { id: 103, name: islands, zoneIds: [103, 104, 105], count: 6 },
    ],
    unmappedTrips: 3,
  });
  expect(mapPickups(geography, [{ id: 57, count: 7 }]).regions[0].count).toBe(7);
});

it('keeps individually mapped zones separate even if their lookup names match', () => {
  const geography = buildGeography(
    { ...boundaries, features: [...boundaries.features, feature(57, 'Corona', 'Queens', 10)] }, zones,
  );
  const result = mapPickups(geography, [{ id: 56, count: 5 }, { id: 57, count: 7 }]);
  expect(result.regions.map(({ zoneIds, count }) => [zoneIds, count])).toEqual([[[57], 7], [[56], 5]]);
});
