import { GeoJSONFeatureCollection } from '../types';

/**
 * Resolves a human-readable street or intersection name for a graph node ID
 * from incident GeoJSON road features.
 */
export function getNodeRoadName(
  geojsonData: GeoJSONFeatureCollection | null | undefined,
  nodeId: number | null | undefined
): string {
  if (!geojsonData?.features || nodeId === null || nodeId === undefined) {
    return nodeId ? `Node #${nodeId}` : '';
  }

  const namedStreets = new Set<string>();
  let fallbackRoadType = '';

  for (const feature of geojsonData.features) {
    const props = feature?.properties;
    if (!props) continue;
    if (props.u === nodeId || props.v === nodeId) {
      const rawName = (props.name || '').trim();
      if (rawName && rawName.toLowerCase() !== 'unnamed road') {
        namedStreets.add(rawName);
      } else if (!fallbackRoadType && props.road_type) {
        fallbackRoadType = props.road_type;
      }
    }
  }

  if (namedStreets.size > 0) {
    return Array.from(namedStreets).slice(0, 2).join(' / ');
  }

  if (fallbackRoadType) {
    const formattedType = fallbackRoadType.replace(/_/g, ' ');
    return `${formattedType.charAt(0).toUpperCase()}${formattedType.slice(1)} Street (#${nodeId})`;
  }

  return `Intersection #${nodeId}`;
}
