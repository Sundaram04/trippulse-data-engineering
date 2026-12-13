import type { TripZone, ZoneBoundaries } from './types';

export const zoneMapName = 'nyc-tlc-zones';

interface Region {
  id: number;
  name: string;
  zoneIds: number[];
}

type Feature = ZoneBoundaries['features'][number];
const labelKey = (borough: string, name: string) => `${borough.trim().toLowerCase()}\n${name.trim().toLowerCase()}`;

export function buildGeography(boundaries: ZoneBoundaries, zones: readonly TripZone[]) {
  const zonesById = new Map(zones.map((zone) => [zone.id, zone]));
  const shapes = new Map<number, Feature>();
  const regions = new Map<number, Region>();
  const labeledRegions = new Map<string, Set<number>>();
  const ids = new Map<number, number>();

  for (const feature of boundaries.features) {
    const { properties, geometry } = feature;
    const id = Number(properties.LocationID ?? properties.location_id ?? properties.locationId ?? properties.locationid ?? properties.id);
    if (!Number.isInteger(id) || !Array.isArray(geometry.coordinates)) continue;
    if (geometry.type !== 'Polygon' && geometry.type !== 'MultiPolygon') continue;
    const polygons = geometry.type === 'Polygon' ? [geometry.coordinates] : geometry.coordinates;
    const shape = shapes.get(id);
    if (shape) {
      (shape.geometry.coordinates as unknown[]).push(...polygons);
      continue;
    }

    const zone = zonesById.get(id);
    const name = typeof properties.zone === 'string' ? properties.zone : zone?.name ?? `Zone ${id}`;
    const borough = typeof properties.borough === 'string' ? properties.borough : zone?.borough ?? '';
    shapes.set(id, { ...feature, properties: { ...properties, name: String(id) }, geometry: { type: 'MultiPolygon', coordinates: [...polygons] } });
    regions.set(id, { id, name, zoneIds: [id] });
    ids.set(id, id);
    const key = labelKey(borough, name);
    const candidates = labeledRegions.get(key) ?? new Set<number>();
    candidates.add(id);
    labeledRegions.set(key, candidates);
  }

  // TLC can assign separate IDs to a geographic label represented by one
  // ID in the boundary source. Only share an unambiguous name/borough match.
  for (const { id, name, borough } of zones) {
    if (ids.has(id)) continue;
    const candidates = labeledRegions.get(labelKey(borough, name));
    if (candidates?.size !== 1) continue;
    const [regionId] = candidates;
    const region = regions.get(regionId)!;
    region.zoneIds.push(id);
    region.zoneIds.sort((left, right) => left - right);
    ids.set(id, regionId);
  }

  const groupedBoundaries: ZoneBoundaries = { type: 'FeatureCollection', features: [...shapes.values()] };
  return { boundaries: groupedBoundaries, regions, ids };
}

export function mapPickups(geography: ReturnType<typeof buildGeography>, zones: readonly { id: number; count: number }[]) {
  const counts = new Map<number, number>();
  let unmappedTrips = 0;
  for (const zone of zones) {
    const id = geography.ids.get(zone.id);
    if (id === undefined) unmappedTrips += zone.count;
    else counts.set(id, (counts.get(id) ?? 0) + zone.count);
  }
  return {
    regions: [...counts].map(([id, count]) => ({ ...geography.regions.get(id)!, count }))
      .sort((left, right) => right.count - left.count || left.id - right.id),
    unmappedTrips,
  };
}
