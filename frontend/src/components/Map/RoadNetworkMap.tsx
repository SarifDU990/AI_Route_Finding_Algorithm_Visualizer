import React, { useEffect, useState, useRef, useMemo } from 'react';
import {
  MapContainer,
  TileLayer,
  GeoJSON,
  CircleMarker,
  Popup,
  Polyline,
  useMap,
  useMapEvents
} from 'react-leaflet';
import L from 'leaflet';
import { useVisualizerStore } from '../../stores/visualizerStore';
import { getNodeRoadName } from '../../utils/roadLabels';
import { EdgeProperties, NodeData, SelectionMode } from '../../types';
import {
  Compass,
  Navigation,
  RefreshCw,
  Eye,
  EyeOff,
  Map as MapIcon,
  Globe,
  Moon,
  Flag,
  MapPin,
  X,
  AlertCircle,
  Activity,
  Lock,
  Unlock,
  MousePointerClick,
  RotateCcw,
  GitCompare,
  CloudRain
} from 'lucide-react';

// Subcomponent to handle map view adjustments
const MapController: React.FC<{ center: [number, number]; zoom: number }> = ({ center, zoom }) => {
  const map = useMap();
  useEffect(() => {
    map.setView(center, zoom);
  }, [center, zoom, map]);

  useEffect(() => {
    const handleResize = () => {
      map.invalidateSize();
    };
    window.addEventListener('resize', handleResize);
    const resizeObserver = new ResizeObserver(() => {
      map.invalidateSize();
    });
    const container = map.getContainer();
    if (container) {
      resizeObserver.observe(container);
    }
    const timer = setTimeout(() => {
      map.invalidateSize();
    }, 250);
    return () => {
      window.removeEventListener('resize', handleResize);
      resizeObserver.disconnect();
      clearTimeout(timer);
    };
  }, [map]);

  return null;
};

// Map click listener component
const MapClickHandler: React.FC<{
  selectionMode: SelectionMode;
  onMapClick: (lat: number, lon: number) => void;
}> = ({ selectionMode, onMapClick }) => {
  useMapEvents({
    click(e) {
      if (selectionMode === 'SOURCE' || selectionMode === 'DESTINATION' || selectionMode === 'WATERLOG') {
        onMapClick(e.latlng.lat, e.latlng.lng);
      }
    },
  });
  return null;
};

// Helper: Haversine distance in meters
const computeHaversine = (lat1: number, lon1: number, lat2: number, lon2: number): number => {
  const R = 6371000;
  const dLat = ((lat2 - lat1) * Math.PI) / 180;
  const dLon = ((lon2 - lon1) * Math.PI) / 180;
  const a =
    Math.sin(dLat / 2) * Math.sin(dLat / 2) +
    Math.cos((lat1 * Math.PI) / 180) *
      Math.cos((lat2 * Math.PI) / 180) *
      Math.sin(dLon / 2) *
      Math.sin(dLon / 2);
  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  return Math.round(R * c);
};

export const RoadNetworkMap: React.FC<{ heightClass?: string }> = ({
  heightClass = 'h-[560px] lg:h-full'
}) => {
  const {
    graphMetadata,
    geojsonData,
    allNodes,
    isLoadingGraph,
    graphError,
    loadGraphData,
    source,
    destination,
    selectionMode,
    setSelectionMode,
    snapWaypoint,
    clearAll,
    activeNodeId,
    discoveredNodeIds,
    expandedNodeIds,
    exploredEdgeIds,
    finalPathNodeIds,
    finalPathEdgeIds,
    result,
    scenarioState,
    selectedEdgeIds,
    toggleSelectedEdge,
    clearSelectedEdges,
    applyClosure,
    applyWaterlogging,
    resetScenario,
    bothDirectionsClosure,
    setBothDirectionsClosure,
    isLoadingScenario,
    comparisonOverlay,
    setComparisonViewFilter,
    clearComparisonOverlay,
  } = useVisualizerStore();

  // Basemap style toggle
  const [basemapStyle, setBasemapStyle] = useState<'dark' | 'osm' | 'satellite'>('dark');

  // Layer toggles & Inspectors
  const [showNodes, setShowNodes] = useState<boolean>(false);
  const [showSearchFrontier, setShowSearchFrontier] = useState<boolean>(true);
  const [selectedEdge, setSelectedEdge] = useState<EdgeProperties | null>(null);
  const [selectedNode, setSelectedNode] = useState<NodeData | null>(null);
  const [isSnapping, setIsSnapping] = useState<boolean>(false);
  const [snappingError, setSnappingError] = useState<string | null>(null);

  const geojsonLayerRef = useRef<L.GeoJSON | null>(null);

  useEffect(() => {
    loadGraphData();
  }, [loadGraphData]);

  // Handle map click for snapping or waterlogging simulation
  const handleMapClick = async (lat: number, lon: number) => {
    setIsSnapping(true);
    setSnappingError(null);
    try {
      if (selectionMode === 'WATERLOG') {
        await applyWaterlogging(lat, lon);
      } else {
        await snapWaypoint(lat, lon);
      }
    } catch (err: any) {
      console.error('Map click action failed:', err);
      setSnappingError(err.message || 'Unable to complete map action.');
    } finally {
      setIsSnapping(false);
    }
  };

  // Node lookup map for coordinates
  const nodeCoordsMap = useMemo(() => {
    const map = new Map<number, { lat: number; lon: number }>();
    allNodes.forEach((n) => map.set(n.id, { lat: n.lat, lon: n.lon }));
    return map;
  }, [allNodes]);

  // Coordinates of the currently active expanded node
  const activeNodeCoord = useMemo(() => {
    if (!activeNodeId) return null;
    return nodeCoordsMap.get(activeNodeId) || null;
  }, [activeNodeId, nodeCoordsMap]);

  // Edge geometry lookup map so route polylines trace exact curved OSM road geometry
  const geojsonEdgeCoordsMap = useMemo(() => {
    const map = new Map<string, [number, number][]>();
    if (!geojsonData?.features) return map;
    geojsonData.features.forEach((feature) => {
      const eid = feature?.properties?.id;
      const coords = feature?.geometry?.coordinates;
      if (eid && Array.isArray(coords) && coords.length > 0) {
        map.set(
          eid,
          coords.map(([lon, lat]) => [lat, lon] as [number, number])
        );
      }
    });
    return map;
  }, [geojsonData]);

  // Shared helper: reconstructs exact road-following polyline from directed edge IDs
  const buildRouteGeometryCoords = (edgePath?: string[], nodePath?: number[]): [number, number][] => {
    if (edgePath && edgePath.length > 0 && geojsonEdgeCoordsMap.size > 0) {
      const stitched: [number, number][] = [];
      let allMatched = true;
      for (const eid of edgePath) {
        const seg = geojsonEdgeCoordsMap.get(eid);
        if (!seg || seg.length === 0) {
          allMatched = false;
          break;
        }
        for (const pt of seg) {
          const prev = stitched[stitched.length - 1];
          if (!prev || prev[0] !== pt[0] || prev[1] !== pt[1]) {
            stitched.push(pt);
          }
        }
      }
      if (allMatched && stitched.length > 1) {
        return stitched;
      }
    }

    if (!nodePath || nodePath.length === 0) return [];
    return nodePath
      .map((id) => nodeCoordsMap.get(id))
      .filter((coord): coord is { lat: number; lon: number } => Boolean(coord))
      .map((coord) => [coord.lat, coord.lon] as [number, number]);
  };

  // Coordinates array for final solution polyline
  const finalPathCoordinates = useMemo(() => {
    if (!result?.solution_found || finalPathNodeIds.size === 0) return [];
    return buildRouteGeometryCoords(result.edge_path, result.node_path);
  }, [result, finalPathNodeIds, nodeCoordsMap, geojsonEdgeCoordsMap]);

  // Coordinates array for simultaneous baseline comparison polyline
  const baselineComparisonCoords = useMemo(() => {
    if (!comparisonOverlay?.baselineNodePath?.length && !comparisonOverlay?.baselineEdgePath?.length) return [];
    return buildRouteGeometryCoords(comparisonOverlay.baselineEdgePath, comparisonOverlay.baselineNodePath);
  }, [comparisonOverlay, nodeCoordsMap, geojsonEdgeCoordsMap]);

  // Coordinates array for simultaneous updated comparison polyline
  const updatedComparisonCoords = useMemo(() => {
    if (!comparisonOverlay?.updatedNodePath?.length && !comparisonOverlay?.updatedEdgePath?.length) return [];
    return buildRouteGeometryCoords(comparisonOverlay.updatedEdgePath, comparisonOverlay.updatedNodePath);
  }, [comparisonOverlay, nodeCoordsMap, geojsonEdgeCoordsMap]);

  // Discovered and expanded nodes coordinates for search visualization
  const searchVisualNodes = useMemo(() => {
    const list: { id: number; lat: number; lon: number; state: 'discovered' | 'expanded' }[] = [];
    if (!showSearchFrontier) return list;

    expandedNodeIds.forEach((id) => {
      const coord = nodeCoordsMap.get(id);
      if (coord && id !== source?.snappedNodeId && id !== destination?.snappedNodeId) {
        list.push({ id, lat: coord.lat, lon: coord.lon, state: 'expanded' });
      }
    });

    discoveredNodeIds.forEach((id) => {
      if (!expandedNodeIds.has(id)) {
        const coord = nodeCoordsMap.get(id);
        if (coord && id !== source?.snappedNodeId && id !== destination?.snappedNodeId) {
          list.push({ id, lat: coord.lat, lon: coord.lon, state: 'discovered' });
        }
      }
    });

    return list;
  }, [showSearchFrontier, discoveredNodeIds, expandedNodeIds, nodeCoordsMap, source, destination]);

  // Road styling based on search events, scenarios, and road hierarchy
  const styleFeature = (feature: any): L.PathOptions => {
    const props = feature?.properties as EdgeProperties;
    const edgeId = props?.id;

    // 0. Simultaneous Before/After Route Comparison Overlay Mode
    if (comparisonOverlay) {
      const { viewFilter, commonEdgeIds, removedEdgeIds, addedDetourEdgeIds } = comparisonOverlay;
      const isCommon = commonEdgeIds.includes(edgeId);
      const isRemoved = removedEdgeIds.includes(edgeId);
      const isAdded = addedDetourEdgeIds.includes(edgeId);

      // Blocked edges always styled with prominent red dashed line
      const mod = scenarioState?.modified_edges?.[edgeId];
      if (mod?.is_blocked) {
        return {
          color: '#ef4444',
          weight: 5.5,
          opacity: 1,
          dashArray: '6, 6',
        };
      }

      if (viewFilter === 'BOTH') {
        if (isCommon) {
          return { color: '#06b6d4', weight: 5.5, opacity: 1 }; // Shared: Cyan solid
        }
        if (isRemoved) {
          return { color: '#2563eb', weight: 5, opacity: 0.95, dashArray: '6, 6' }; // Original/Removed: Blue dashed
        }
        if (isAdded) {
          return { color: '#10b981', weight: 6, opacity: 1 }; // Updated/Detour: Emerald solid
        }
      } else if (viewFilter === 'ORIGINAL') {
        if (isCommon || isRemoved) {
          return { color: '#2563eb', weight: 5.5, opacity: 0.95, dashArray: '6, 6' };
        }
      } else if (viewFilter === 'UPDATED') {
        if (isCommon || isAdded) {
          return { color: '#10b981', weight: 6, opacity: 1 };
        }
      } else if (viewFilter === 'CHANGED_ONLY') {
        if (isRemoved) {
          return { color: '#2563eb', weight: 5.5, opacity: 0.95, dashArray: '6, 6' };
        }
        if (isAdded) {
          return { color: '#10b981', weight: 6, opacity: 1 };
        }
      }
    }

    // 1. Final solution path edge (active single search)
    if (finalPathEdgeIds.has(edgeId)) {
      return {
        color: '#10b981', // Vivid Emerald Green
        weight: 6,
        opacity: 1,
      };
    }

    // 2. Explored edge during search playback
    if (exploredEdgeIds.has(edgeId)) {
      return {
        color: '#06b6d4', // Cyan 500
        weight: 3.5,
        opacity: 0.9,
      };
    }

    // 3. User selected edge in Road Selection mode
    if (selectedEdgeIds.includes(edgeId)) {
      return {
        color: '#facc15', // Bright Amber highlight
        weight: 6,
        opacity: 1,
      };
    }

    // 4. User clicked inspector edge
    if (selectedEdge && selectedEdge.id === edgeId) {
      return {
        color: '#facc15', // Bright Amber highlight
        weight: 5,
        opacity: 1,
      };
    }

    // 5. Environmental Scenario Modifiers (Traffic Congestion & Road Closures)
    const mod = scenarioState?.modified_edges?.[edgeId];
    if (mod) {
      if (mod.is_blocked) {
        return {
          color: '#dc2626', // Crimson Red
          weight: 4.5,
          opacity: 1,
          dashArray: '6, 6',
        };
      }
      if (mod.traffic_level === 'SEVERE' || mod.traffic_multiplier >= 3.5) {
        return {
          color: '#ef4444', // Red 500
          weight: 4.2,
          opacity: 0.95,
        };
      }
      if (mod.traffic_level === 'HEAVY' || mod.traffic_multiplier >= 2.0) {
        return {
          color: '#f97316', // Orange 500
          weight: 3.8,
          opacity: 0.9,
        };
      }
      if (mod.traffic_level === 'MODERATE' || mod.traffic_multiplier >= 1.3) {
        return {
          color: '#eab308', // Yellow 500
          weight: 3.4,
          opacity: 0.85,
        };
      }
    }

    // 6. Default hierarchy styling
    const roadType = props?.road_type || '';
    if (roadType.includes('primary') || roadType.includes('trunk')) {
      return {
        color: '#38bdf8', // Sky Blue
        weight: 3.5,
        opacity: 0.85,
      };
    } else if (roadType.includes('secondary')) {
      return {
        color: '#fbbf24', // Amber
        weight: 2.8,
        opacity: 0.8,
      };
    } else if (roadType.includes('tertiary')) {
      return {
        color: '#c084fc', // Bright Purple
        weight: 2.2,
        opacity: 0.75,
      };
    }

    // Residential & local roads
    return {
      color: basemapStyle === 'osm' ? '#475569' : '#94a3b8',
      weight: 1.6,
      opacity: 0.7,
    };
  };

  const onEachFeature = (feature: any, layer: L.Layer) => {
    const props = feature.properties as EdgeProperties;
    layer.on({
      click: () => {
        if (selectionMode === 'ROAD_SELECT') {
          toggleSelectedEdge(props.id);
          setSelectedEdge(props);
          setSelectedNode(null);
        } else if (selectionMode === 'NONE') {
          setSelectedEdge(props);
          setSelectedNode(null);
        }
      },
      mouseover: (e) => {
        const target = e.target;
        if (!selectedEdge || selectedEdge.id !== props.id) {
          target.setStyle({ weight: 4.5, opacity: 1 });
        }
      },
      mouseout: (e) => {
        const target = e.target;
        if (!selectedEdge || selectedEdge.id !== props.id) {
          if (geojsonLayerRef.current) {
            geojsonLayerRef.current.resetStyle(target);
          }
        }
      },
    });
  };

  // Re-apply style dynamically when scenarios or playback state changes
  useEffect(() => {
    if (geojsonLayerRef.current) {
      geojsonLayerRef.current.setStyle(styleFeature);
    }
  }, [scenarioState, selectedEdgeIds, finalPathEdgeIds, exploredEdgeIds, selectedEdge]);

  const centerCoordinates: [number, number] = useMemo(() => {
    if (graphMetadata?.center) {
      return [graphMetadata.center.lat, graphMetadata.center.lon];
    }
    return [23.7461, 90.3742];
  }, [graphMetadata]);

  // Air-line distance between Source and Destination
  const airLineDistance = useMemo(() => {
    if (source && destination) {
      return computeHaversine(
        source.nodeLat,
        source.nodeLon,
        destination.nodeLat,
        destination.nodeLon
      );
    }
    return null;
  }, [source, destination]);

  return (
    <div className={`${heightClass} bg-slate-950 rounded-2xl border border-slate-800 overflow-hidden shadow-2xl flex flex-col`}>
      {/* Integrated Compact Map Header Bar */}
      <div className="px-3 py-2 bg-slate-900/95 border-b border-slate-800 flex flex-wrap items-center justify-between gap-2 shrink-0">
        {/* Title & Metadata */}
        <div className="flex items-center gap-2">
          <div className="p-1.5 bg-blue-600/10 border border-blue-500/20 rounded-lg text-blue-400">
            <Compass className="w-4 h-4" />
          </div>
          <div>
            <h3 className="text-xs font-bold text-white flex items-center gap-1.5">
              Mode 1: Dhanmondi Road Network
              <span className="text-[10px] font-mono px-1.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                3,416 nodes · 6,961 edges
              </span>
            </h3>
          </div>
        </div>

        {/* Action Controls */}
        <div className="flex flex-wrap items-center gap-1.5">
          {/* Waypoint & Tool Selection Mode Buttons */}
          <div className="flex items-center bg-slate-950 p-0.5 rounded-lg border border-slate-800">
            <button
              onClick={() => setSelectionMode(selectionMode === 'SOURCE' ? 'NONE' : 'SOURCE')}
              disabled={isSnapping}
              className={`inline-flex items-center gap-1 px-2 py-1 rounded-md text-[11px] font-semibold transition-all ${
                selectionMode === 'SOURCE'
                  ? 'bg-blue-600 text-white shadow-md shadow-blue-600/40'
                  : source
                  ? 'text-blue-400 hover:text-white bg-blue-600/10'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Navigation className={`w-3 h-3 ${isSnapping && selectionMode === 'SOURCE' ? 'animate-spin' : ''}`} />
              {source ? `Src #${source.snappedNodeId}` : 'Set Source'}
            </button>

            <button
              onClick={() => setSelectionMode(selectionMode === 'DESTINATION' ? 'NONE' : 'DESTINATION')}
              disabled={isSnapping}
              className={`inline-flex items-center gap-1 px-2 py-1 rounded-md text-[11px] font-semibold transition-all ${
                selectionMode === 'DESTINATION'
                  ? 'bg-red-600 text-white shadow-md shadow-red-600/40'
                  : destination
                  ? 'text-red-400 hover:text-white bg-red-600/10'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Flag className={`w-3 h-3 ${isSnapping && selectionMode === 'DESTINATION' ? 'animate-spin' : ''}`} />
              {destination ? `Dst #${destination.snappedNodeId}` : 'Set Destination'}
            </button>

            <button
              onClick={() => setSelectionMode(selectionMode === 'ROAD_SELECT' ? 'NONE' : 'ROAD_SELECT')}
              className={`inline-flex items-center gap-1 px-2 py-1 rounded-md text-[11px] font-semibold transition-all ${
                selectionMode === 'ROAD_SELECT'
                  ? 'bg-amber-500 text-slate-950 font-bold'
                  : selectedEdgeIds.length > 0
                  ? 'text-amber-400 hover:text-white bg-amber-600/10'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
              title="Toggle Road Selection Mode to pick road segments on the map"
            >
              <MousePointerClick className="w-3 h-3" />
              {selectedEdgeIds.length > 0 ? `Roads (${selectedEdgeIds.length})` : 'Select Roads'}
            </button>

            <button
              onClick={() => setSelectionMode(selectionMode === 'WATERLOG' ? 'NONE' : 'WATERLOG')}
              disabled={isLoadingScenario}
              className={`inline-flex items-center gap-1 px-2 py-1 rounded-md text-[11px] font-semibold transition-all ${
                selectionMode === 'WATERLOG'
                  ? 'bg-cyan-500 text-slate-950 font-bold'
                  : 'text-slate-400 hover:text-cyan-300'
              }`}
              title="Click on the map to simulate sudden heavy rain waterlogging"
            >
              <CloudRain className="w-3 h-3 text-cyan-400" />
              Waterlogging
            </button>

            {selectedEdgeIds.length > 0 && (
              <div className="flex items-center gap-1 ml-1 border-l border-slate-800 pl-1">
                <button
                  onClick={() => applyClosure([], true, bothDirectionsClosure)}
                  disabled={isLoadingScenario}
                  className="inline-flex items-center gap-1 px-2 py-1 rounded-md text-[11px] font-bold bg-red-600 hover:bg-red-500 disabled:opacity-50 text-white transition-all"
                >
                  <Lock className="w-3 h-3" />
                  Block ({selectedEdgeIds.length})
                </button>
                <button
                  onClick={() => applyClosure([], false, bothDirectionsClosure)}
                  disabled={isLoadingScenario}
                  className="inline-flex items-center gap-1 px-2 py-1 rounded-md text-[11px] font-semibold bg-slate-800 hover:bg-slate-700 disabled:opacity-50 text-slate-200 transition-all"
                >
                  <Unlock className="w-3 h-3 text-slate-400" />
                  Unblock
                </button>
                <button
                  onClick={clearSelectedEdges}
                  className="px-1.5 py-1 rounded-md text-[11px] text-amber-400 hover:text-red-300 transition-all"
                  title="Clear selected road segments"
                >
                  <X className="w-3 h-3" />
                </button>
              </div>
            )}

            {(source || destination) && (
              <button
                onClick={clearAll}
                className="px-1.5 py-1 rounded-md text-[11px] text-slate-400 hover:text-red-300 transition-all"
                title="Clear selected source and destination"
              >
                <X className="w-3 h-3" />
              </button>
            )}
          </div>

          {Boolean(scenarioState && scenarioState.blocked_edges_count > 0) && (
            <div className="flex items-center gap-1 bg-red-950/60 border border-red-500/40 px-2 py-1 rounded-lg text-[11px]">
              <Lock className="w-3 h-3 text-red-400" />
              <span className="font-bold text-red-300">{scenarioState?.blocked_edges_count}</span>
              <button
                onClick={() => resetScenario()}
                disabled={isLoadingScenario}
                className="ml-0.5 inline-flex items-center gap-1 text-[10px] text-slate-200 hover:text-white bg-red-900/50 hover:bg-red-800/70 px-1.5 py-0.5 rounded transition-all font-semibold"
                title="Reset all closures and re-open all roads"
              >
                <RotateCcw className="w-2.5 h-2.5 text-red-300" />
                Reset
              </button>
            </div>
          )}

          {/* Basemap Switcher */}
          <div className="flex items-center bg-slate-950 p-0.5 rounded-lg border border-slate-800">
            <button
              onClick={() => setBasemapStyle('dark')}
              className={`inline-flex items-center gap-1 px-2 py-1 rounded-md text-[11px] font-semibold transition-all ${
                basemapStyle === 'dark' ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Moon className="w-3 h-3" />
              Dark
            </button>
            <button
              onClick={() => setBasemapStyle('osm')}
              className={`inline-flex items-center gap-1 px-2 py-1 rounded-md text-[11px] font-semibold transition-all ${
                basemapStyle === 'osm' ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <MapIcon className="w-3 h-3" />
              OSM
            </button>
            <button
              onClick={() => setBasemapStyle('satellite')}
              className={`inline-flex items-center gap-1 px-2 py-1 rounded-md text-[11px] font-semibold transition-all ${
                basemapStyle === 'satellite' ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Globe className="w-3 h-3" />
              Sat
            </button>
          </div>

          {/* Toggle Intersections & Search Nodes */}
          <div className="flex items-center bg-slate-950 p-0.5 rounded-lg border border-slate-800">
            <button
              onClick={() => setShowSearchFrontier(!showSearchFrontier)}
              className={`inline-flex items-center gap-1 px-2 py-1 rounded-md text-[11px] font-semibold transition-all ${
                showSearchFrontier
                  ? 'bg-cyan-600/20 text-cyan-300 border border-cyan-500/30'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
              title="Toggle search frontier node markers"
            >
              <Activity className="w-3 h-3" />
              Frontier
            </button>

            <button
              onClick={() => setShowNodes(!showNodes)}
              className={`inline-flex items-center gap-1 px-2 py-1 rounded-md text-[11px] font-semibold transition-all ${
                showNodes
                  ? 'bg-purple-600/20 text-purple-300 border border-purple-500/30'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
              title="Toggle all 3,416 OSM intersection nodes"
            >
              {showNodes ? <Eye className="w-3 h-3 text-purple-400" /> : <EyeOff className="w-3 h-3" />}
              Nodes
            </button>
          </div>
        </div>
      </div>

      {/* Map Canvas Container */}
      <div className="flex-1 min-h-0 relative w-full">
        {/* Active Mode Banner */}
        {selectionMode !== 'NONE' && (
          <div
            className={`absolute top-4 left-1/2 -translate-x-1/2 z-[600] px-5 py-2 rounded-full border backdrop-blur-md text-xs font-bold shadow-2xl flex items-center gap-2 animate-bounce ${
              selectionMode === 'SOURCE'
                ? 'bg-blue-900/90 border-blue-400 text-blue-100'
                : selectionMode === 'DESTINATION'
                ? 'bg-red-900/90 border-red-400 text-red-100'
                : selectionMode === 'WATERLOG'
                ? 'bg-cyan-900/90 border-cyan-400 text-cyan-100'
                : 'bg-amber-900/90 border-amber-400 text-amber-100'
            }`}
          >
            <MapPin className="w-4 h-4 animate-pulse" />
            {selectionMode === 'SOURCE'
              ? 'Click anywhere on the map to set Source location'
              : selectionMode === 'DESTINATION'
              ? 'Click anywhere on the map to set Destination location'
              : selectionMode === 'WATERLOG'
              ? 'Click anywhere on the map to simulate Heavy Rain & Waterlogging (120m flood + 300m spillover)'
              : 'Click road segments on map to select/unselect for traffic or closure'}
          </div>
        )}

        {/* Snapping Error Toast */}
        {snappingError && (
          <div className="absolute top-16 left-1/2 -translate-x-1/2 z-[600] px-4 py-2 rounded-xl bg-red-950/90 border border-red-700 text-red-200 text-xs shadow-2xl flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{snappingError}</span>
            <button onClick={() => setSnappingError(null)} className="ml-2 hover:text-white">
              <X className="w-3 h-3" />
            </button>
          </div>
        )}

        {isLoadingGraph && (
          <div className="absolute inset-0 bg-slate-950/80 backdrop-blur-sm z-[1000] flex flex-col items-center justify-center text-slate-300">
            <RefreshCw className="w-10 h-10 animate-spin text-blue-500 mb-3" />
            <p className="text-sm font-semibold">Loading Dhanmondi road geometries...</p>
            <p className="text-xs text-slate-500 mt-1">Parsing GeoJSON LineStrings & nodes</p>
          </div>
        )}

        {graphError && (
          <div className="absolute inset-0 bg-slate-950/90 z-[1000] flex flex-col items-center justify-center p-6 text-center">
            <p className="text-red-400 font-semibold mb-2">Error Loading Road Network</p>
            <p className="text-xs text-slate-400 max-w-md mb-4">{graphError}</p>
            <button
              onClick={loadGraphData}
              className="px-4 py-2 rounded-xl text-xs font-semibold bg-blue-600 hover:bg-blue-500 text-white"
            >
              Retry Extraction
            </button>
          </div>
        )}

        <MapContainer
          center={centerCoordinates}
          zoom={15}
          minZoom={13}
          maxZoom={19}
          className="w-full h-full z-0"
          style={{ background: '#090d16' }}
        >
          <MapController center={centerCoordinates} zoom={15} />
          <MapClickHandler selectionMode={selectionMode} onMapClick={handleMapClick} />

          {/* Basemap Tiles */}
          {basemapStyle === 'osm' && (
            <TileLayer
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              maxZoom={19}
            />
          )}

          {basemapStyle === 'dark' && (
            <TileLayer
              className="dark-tiles"
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              maxZoom={19}
            />
          )}

          {basemapStyle === 'satellite' && (
            <TileLayer
              attribution='Tiles &copy; Esri &mdash; Source: Esri, i-cubed, USDA, USGS, AEX, GeoEye, Getmapping, Aerogrid, IGN, IGP, UPR-EGP, and the GIS User Community'
              url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
              maxZoom={19}
            />
          )}

          {/* Real Road Network Layer (GeoJSON) */}
          {geojsonData && (
            <GeoJSON
              ref={geojsonLayerRef}
              key={`geojson-${basemapStyle}-${exploredEdgeIds.size}-${finalPathEdgeIds.size}-${comparisonOverlay?.viewFilter || 'none'}-${comparisonOverlay?.commonEdgeIds?.length || 0}`}
              data={geojsonData as any}
              style={styleFeature}
              onEachFeature={onEachFeature}
            />
          )}

          {/* Search Frontier Discovered & Expanded Nodes */}
          {searchVisualNodes.map((n) => (
            <CircleMarker
              key={`search-node-${n.id}`}
              center={[n.lat, n.lon]}
              radius={n.state === 'expanded' ? 4.5 : 3.5}
              pathOptions={{
                fillColor: n.state === 'expanded' ? '#f59e0b' : '#06b6d4',
                fillOpacity: 0.9,
                color: '#ffffff',
                weight: 1,
              }}
            >
              <Popup>
                <div className="p-1 text-slate-900 text-xs">
                  <p className="font-bold">
                    {n.state === 'expanded' ? 'Expanded Node' : 'Discovered Frontier'} #{n.id}
                  </p>
                  <p className="text-[11px] text-slate-600 font-mono">
                    {n.lat.toFixed(5)}, {n.lon.toFixed(5)}
                  </p>
                </div>
              </Popup>
            </CircleMarker>
          ))}

          {/* Active Node (Gold Pulsing Marker) */}
          {activeNodeCoord && (
            <CircleMarker
              center={[activeNodeCoord.lat, activeNodeCoord.lon]}
              radius={9}
              pathOptions={{
                fillColor: '#facc15', // Bright Amber/Yellow
                fillOpacity: 1,
                color: '#ffffff',
                weight: 3.5,
              }}
            >
              <Popup>
                <div className="p-1 text-slate-900 text-xs">
                  <p className="font-bold text-amber-600">Currently Evaluating Node #{activeNodeId}</p>
                  <p className="text-[11px] text-slate-600 font-mono">
                    {activeNodeCoord.lat.toFixed(5)}, {activeNodeCoord.lon.toFixed(5)}
                  </p>
                </div>
              </Popup>
            </CircleMarker>
          )}

          {/* Simultaneous Route Comparison Overlay Polylines */}
          {comparisonOverlay && (
            <>
              {/* Baseline/Original Route Polyline (Blue dashed) */}
              {(comparisonOverlay.viewFilter === 'BOTH' || comparisonOverlay.viewFilter === 'ORIGINAL') &&
                baselineComparisonCoords.length > 1 && (
                  <Polyline
                    positions={baselineComparisonCoords}
                    pathOptions={{
                      color: '#2563eb', // Royal Blue
                      weight: 5,
                      dashArray: '8, 8',
                      opacity: 0.95,
                      lineCap: 'round',
                      lineJoin: 'round',
                    }}
                  >
                    <Popup>
                      <div className="p-1 text-slate-900 text-xs">
                        <p className="font-bold text-blue-700">Original / Baseline Route</p>
                        <p className="text-[11px] text-slate-600">{comparisonOverlay.baselineName}</p>
                        <p className="text-[11px] font-semibold text-slate-700 mt-0.5">
                          Scenario Version: v{comparisonOverlay.baselineScenarioVersion}
                        </p>
                        <p className="text-[11px] text-blue-600 font-mono mt-0.5">
                          Distance: {comparisonOverlay.baselineDistanceM.toFixed(1)} m | Time: {comparisonOverlay.baselineTravelTimeS.toFixed(1)} s
                        </p>
                      </div>
                    </Popup>
                  </Polyline>
                )}

              {/* Updated/Replanned Route Polyline (Emerald solid) */}
              {(comparisonOverlay.viewFilter === 'BOTH' || comparisonOverlay.viewFilter === 'UPDATED') &&
                updatedComparisonCoords.length > 1 && (
                  <>
                    <Polyline
                      positions={updatedComparisonCoords}
                      pathOptions={{
                        color: '#059669',
                        weight: 8,
                        opacity: 0.4,
                        lineCap: 'round',
                        lineJoin: 'round',
                      }}
                    />
                    <Polyline
                      positions={updatedComparisonCoords}
                      pathOptions={{
                        color: '#10b981', // Vivid Emerald Green
                        weight: 5,
                        opacity: 1.0,
                        lineCap: 'round',
                        lineJoin: 'round',
                      }}
                    >
                      <Popup>
                        <div className="p-1 text-slate-900 text-xs">
                          <p className="font-bold text-emerald-700">Updated / Replanned Route</p>
                          <p className="text-[11px] text-slate-600">{comparisonOverlay.updatedName}</p>
                          <p className="text-[11px] font-semibold text-slate-700 mt-0.5">
                            Scenario Version: v{comparisonOverlay.updatedScenarioVersion}
                          </p>
                          <p className="text-[11px] text-emerald-600 font-mono mt-0.5">
                            Distance: {comparisonOverlay.updatedDistanceM.toFixed(1)} m | Time: {comparisonOverlay.updatedTravelTimeS.toFixed(1)} s
                          </p>
                        </div>
                      </Popup>
                    </Polyline>
                  </>
                )}
            </>
          )}

          {/* Standard Final Solution Route Highlight Polyline (When not in comparison mode) */}
          {!comparisonOverlay && finalPathCoordinates.length > 1 && (
            <>
              {/* Outer Glow */}
              <Polyline
                positions={finalPathCoordinates}
                pathOptions={{
                  color: '#059669',
                  weight: 8,
                  opacity: 0.5,
                  lineCap: 'round',
                  lineJoin: 'round',
                }}
              />
              {/* Core Path */}
              <Polyline
                positions={finalPathCoordinates}
                pathOptions={{
                  color: '#10b981', // Vivid Emerald Green
                  weight: 4.5,
                  opacity: 1.0,
                  lineCap: 'round',
                  lineJoin: 'round',
                }}
              />
            </>
          )}

          {/* All Intersection Nodes Layer (Toggleable) */}
          {showNodes &&
            allNodes.map((node) => (
              <CircleMarker
                key={`all-node-${node.id}`}
                center={[node.lat, node.lon]}
                radius={3}
                pathOptions={{
                  fillColor: selectedNode?.id === node.id ? '#facc15' : '#9333ea',
                  fillOpacity: 0.8,
                  color: '#ffffff',
                  weight: 0.8,
                }}
                eventHandlers={{
                  click: () => {
                    if (selectionMode === 'NONE') {
                      setSelectedNode(node);
                      setSelectedEdge(null);
                    }
                  },
                }}
              >
                <Popup>
                  <div className="p-1 text-slate-900 text-xs">
                    <p className="font-bold">Intersection #{node.id}</p>
                    <p className="text-[11px] text-slate-600">
                      {node.lat.toFixed(5)}, {node.lon.toFixed(5)}
                    </p>
                    <p className="text-[11px] font-semibold text-purple-700 mt-1">
                      Degree / Connected Roads: {node.street_count}
                    </p>
                  </div>
                </Popup>
              </CircleMarker>
            ))}

          {/* Source Markers & Connector Line */}
          {source && (
            <>
              <CircleMarker
                center={[source.clickedLat ?? source.nodeLat, source.clickedLon ?? source.nodeLon]}
                radius={7}
                pathOptions={{
                  color: '#60a5fa',
                  fillColor: '#93c5fd',
                  fillOpacity: 0.4,
                  weight: 2,
                  dashArray: '3, 3',
                }}
              >
                <Popup>
                  <div className="p-1 text-slate-900 text-xs">
                    <p className="font-bold text-blue-600">Original Clicked Location</p>
                    <p className="text-[11px] text-slate-600">
                      {(source.clickedLat ?? source.nodeLat).toFixed(6)}, {(source.clickedLon ?? source.nodeLon).toFixed(6)}
                    </p>
                  </div>
                </Popup>
              </CircleMarker>

              <CircleMarker
                center={[source.nodeLat, source.nodeLon]}
                radius={9}
                pathOptions={{
                  color: '#ffffff',
                  fillColor: '#2563eb', // Royal Blue
                  fillOpacity: 1,
                  weight: 3,
                }}
              >
                <Popup>
                  <div className="p-1 text-slate-900 text-xs">
                    <p className="font-bold text-blue-700">
                      Source: {getNodeRoadName(geojsonData, source.snappedNodeId)}
                    </p>
                    <p className="text-[11px] font-mono text-slate-700">
                      Node #{source.snappedNodeId}
                    </p>
                    <p className="text-[11px] text-slate-600">
                      {source.nodeLat.toFixed(6)}, {source.nodeLon.toFixed(6)}
                    </p>
                    <p className="text-[11px] font-semibold text-emerald-600 mt-1">
                      Snapping Distance: {source.distanceMeters ?? 0} m
                    </p>
                  </div>
                </Popup>
              </CircleMarker>

              <Polyline
                positions={[
                  [source.clickedLat ?? source.nodeLat, source.clickedLon ?? source.nodeLon],
                  [source.nodeLat, source.nodeLon],
                ]}
                pathOptions={{
                  color: '#3b82f6',
                  weight: 2.5,
                  dashArray: '6, 6',
                  opacity: 0.9,
                }}
              />
            </>
          )}

          {/* Destination Markers & Connector Line */}
          {destination && (
            <>
              <CircleMarker
                center={[destination.clickedLat ?? destination.nodeLat, destination.clickedLon ?? destination.nodeLon]}
                radius={7}
                pathOptions={{
                  color: '#f87171',
                  fillColor: '#fca5a5',
                  fillOpacity: 0.4,
                  weight: 2,
                  dashArray: '3, 3',
                }}
              >
                <Popup>
                  <div className="p-1 text-slate-900 text-xs">
                    <p className="font-bold text-red-600">Original Clicked Location</p>
                    <p className="text-[11px] text-slate-600">
                      {(destination.clickedLat ?? destination.nodeLat).toFixed(6)}, {(destination.clickedLon ?? destination.nodeLon).toFixed(6)}
                    </p>
                  </div>
                </Popup>
              </CircleMarker>

              <CircleMarker
                center={[destination.nodeLat, destination.nodeLon]}
                radius={9}
                pathOptions={{
                  color: '#ffffff',
                  fillColor: '#dc2626', // Crimson Red
                  fillOpacity: 1,
                  weight: 3,
                }}
              >
                <Popup>
                  <div className="p-1 text-slate-900 text-xs">
                    <p className="font-bold text-red-700">
                      Destination: {getNodeRoadName(geojsonData, destination.snappedNodeId)}
                    </p>
                    <p className="text-[11px] font-mono text-slate-700">
                      Node #{destination.snappedNodeId}
                    </p>
                    <p className="text-[11px] text-slate-600">
                      {destination.nodeLat.toFixed(6)}, {destination.nodeLon.toFixed(6)}
                    </p>
                    <p className="text-[11px] font-semibold text-emerald-600 mt-1">
                      Snapping Distance: {destination.distanceMeters ?? 0} m
                    </p>
                  </div>
                </Popup>
              </CircleMarker>

              <Polyline
                positions={[
                  [destination.clickedLat ?? destination.nodeLat, destination.clickedLon ?? destination.nodeLon],
                  [destination.nodeLat, destination.nodeLon],
                ]}
                pathOptions={{
                  color: '#ef4444',
                  weight: 2.5,
                  dashArray: '6, 6',
                  opacity: 0.9,
                }}
              />
            </>
          )}

          {/* Straight-line Haversine Connection */}
          {source && destination && (
            <Polyline
              positions={[
                [source.nodeLat, source.nodeLon],
                [destination.nodeLat, destination.nodeLon],
              ]}
              pathOptions={{
                color: '#64748b',
                weight: 1.5,
                dashArray: '4, 8',
                opacity: 0.6,
              }}
            />
          )}
        </MapContainer>

        {/* Top-Center Floating Comparison Control Bar */}
        {comparisonOverlay && (
          <div className="absolute top-4 left-1/2 -translate-x-1/2 z-[1000] bg-slate-900/95 backdrop-blur-md border border-slate-700/80 shadow-2xl rounded-2xl px-4 py-2.5 flex flex-col md:flex-row items-center gap-3 text-xs">
            <div className="flex items-center gap-2">
              <div className="p-1.5 bg-blue-500/20 rounded-lg text-blue-400">
                <GitCompare className="w-4 h-4" />
              </div>
              <div>
                <p className="font-bold text-white flex items-center gap-1.5 text-xs">
                  <span>Comparison:</span>
                  <span className="text-blue-400 font-mono">{comparisonOverlay.baselineName} (v{comparisonOverlay.baselineScenarioVersion})</span>
                  <span className="text-slate-500">vs</span>
                  <span className="text-emerald-400 font-mono">{comparisonOverlay.updatedName} (v{comparisonOverlay.updatedScenarioVersion})</span>
                </p>
                <p className="text-[10px] text-slate-400">
                  Shared: <span className="text-cyan-300 font-mono font-semibold">{comparisonOverlay.commonEdgeIds.length}</span> | Removed: <span className="text-blue-300 font-mono font-semibold">{comparisonOverlay.removedEdgeIds.length}</span> | Detour: <span className="text-emerald-300 font-mono font-semibold">+{comparisonOverlay.addedDetourEdgeIds.length}</span>
                </p>
              </div>
            </div>

            {/* Filter Buttons */}
            <div className="flex items-center gap-1 bg-slate-950 p-1 rounded-xl border border-slate-800">
              <button
                onClick={() => setComparisonViewFilter('BOTH')}
                className={`px-2.5 py-1 rounded-lg text-xs font-semibold transition-all ${
                  comparisonOverlay.viewFilter === 'BOTH'
                    ? 'bg-blue-600 text-white shadow'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                Both Routes
              </button>
              <button
                onClick={() => setComparisonViewFilter('ORIGINAL')}
                className={`px-2.5 py-1 rounded-lg text-xs font-semibold transition-all ${
                  comparisonOverlay.viewFilter === 'ORIGINAL'
                    ? 'bg-blue-600 text-white shadow'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                Original Route
              </button>
              <button
                onClick={() => setComparisonViewFilter('UPDATED')}
                className={`px-2.5 py-1 rounded-lg text-xs font-semibold transition-all ${
                  comparisonOverlay.viewFilter === 'UPDATED'
                    ? 'bg-emerald-600 text-white shadow'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                Updated Route
              </button>
              <button
                onClick={() => setComparisonViewFilter('CHANGED_ONLY')}
                className={`px-2.5 py-1 rounded-lg text-xs font-semibold transition-all ${
                  comparisonOverlay.viewFilter === 'CHANGED_ONLY'
                    ? 'bg-amber-600 text-white shadow'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                Changed Segments
              </button>
              <button
                onClick={clearComparisonOverlay}
                className="px-2 py-1 text-slate-400 hover:text-red-400 transition-colors ml-1"
                title="Clear Comparison"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        )}

        {/* Map Legend Floating Widget */}
        <div className="absolute bottom-4 left-4 z-[500] bg-slate-900/90 backdrop-blur-md border border-slate-800 rounded-xl p-3 text-xs shadow-xl space-y-1.5">
          <p className="font-bold text-white text-[11px] uppercase tracking-wider mb-1">
            {comparisonOverlay ? 'Route Comparison Key' : 'Map Visualization Key'}
          </p>

          {comparisonOverlay ? (
            <>
              <div className="flex items-center gap-2">
                <span className="w-4 h-0 border-t-2 border-dashed border-blue-500"></span>
                <span className="text-blue-400 font-semibold">Original / Removed Segment (v{comparisonOverlay.baselineScenarioVersion})</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="w-4 h-1.5 bg-emerald-500 rounded-full"></span>
                <span className="text-emerald-300 font-semibold">Updated Detour Segment (v{comparisonOverlay.updatedScenarioVersion})</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="w-4 h-1.5 bg-cyan-400 rounded-full"></span>
                <span className="text-cyan-300 font-semibold">Shared Common Segment</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="w-4 h-0 border-t-2 border-dashed border-red-500"></span>
                <span className="text-red-400 font-semibold">Blocked / Closed Road</span>
              </div>
            </>
          ) : (
            <>
              <div className="flex items-center gap-2">
                <span className="w-3.5 h-3.5 rounded-full bg-blue-600 border border-white"></span>
                <span className="text-slate-200">Source (Origin)</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="w-3.5 h-3.5 rounded-full bg-red-600 border border-white"></span>
                <span className="text-slate-200">Destination (Goal)</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="w-3.5 h-3.5 rounded-full bg-cyan-400"></span>
                <span className="text-slate-300">Frontier / Discovered</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="w-3.5 h-3.5 rounded-full bg-amber-400"></span>
                <span className="text-slate-300">Expanded Node</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="w-4 h-1.5 bg-emerald-500 rounded-full"></span>
                <span className="text-emerald-300 font-semibold">Final Solution Path</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="w-4 h-1.5 bg-amber-400 rounded-full"></span>
                <span className="text-amber-300 font-semibold">Selected Segment</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="w-4 h-0 border-t-2 border-dashed border-red-500"></span>
                <span className="text-red-400 font-semibold">Blocked / Closed Road</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="w-4 h-1.5 bg-orange-500 rounded-full"></span>
                <span className="text-orange-300">Congested Road</span>
              </div>
            </>
          )}

          {airLineDistance !== null && (
            <div className="pt-1.5 border-t border-slate-800 text-[10px] text-slate-400">
              Euclidean span: <span className="text-white font-mono font-bold">{airLineDistance} m</span>
            </div>
          )}
        </div>

        {/* Selected Edge / Node Floating Card */}
        {selectedEdge && (
          <div className="absolute top-4 right-4 z-[500] max-w-xs bg-slate-900/95 backdrop-blur-md border border-slate-800 rounded-xl p-3 text-xs shadow-xl space-y-1.5 text-slate-300">
            <div className="flex items-center justify-between font-bold text-white border-b border-slate-800 pb-1">
              <span className="flex items-center gap-1.5">
                <Compass className="w-3.5 h-3.5 text-blue-400" />
                Road Segment #{selectedEdge.id}
              </span>
              <button onClick={() => setSelectedEdge(null)} className="hover:text-red-400">
                <X className="w-3 h-3" />
              </button>
            </div>
            <p className="font-semibold text-white">{selectedEdge.name || 'Unnamed Road'}</p>
            <div className="grid grid-cols-2 gap-1 text-[11px] text-slate-400">
              <p>Type: <span className="text-slate-200">{selectedEdge.road_type}</span></p>
              <p>Length: <span className="text-slate-200">{selectedEdge.length} m</span></p>
              <p>Base Speed: <span className="text-slate-200">{selectedEdge.base_speed_kph} km/h</span></p>
              <p>One-way: <span className="text-slate-200">{selectedEdge.oneway ? 'Yes' : 'No'}</span></p>
            </div>

            {/* Environmental Scenario Status & Interactive Actions */}
            {(() => {
              const mod = scenarioState?.modified_edges?.[selectedEdge.id];
              const isBlocked = Boolean(mod?.is_blocked);
              const isSelected = selectedEdgeIds.includes(selectedEdge.id);

              return (
                <div className="pt-2 border-t border-slate-800/80 space-y-2 text-[11px]">
                  <div className="flex items-center justify-between">
                    <span className="text-slate-400">Status:</span>
                    {isBlocked ? (
                      <span className="font-bold text-red-400 bg-red-950/60 px-2 py-0.5 rounded border border-red-500/40 flex items-center gap-1">
                        <Lock className="w-3 h-3" /> BLOCKED / CLOSED
                      </span>
                    ) : (
                      <span className="font-bold text-emerald-400 bg-emerald-950/60 px-2 py-0.5 rounded border border-emerald-500/40 flex items-center gap-1">
                        <Unlock className="w-3 h-3" /> OPEN
                      </span>
                    )}
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-400">Traffic Level:</span>
                    <span className="font-semibold text-amber-300">
                      {mod?.traffic_level || 'FREE_FLOW'} ({mod?.traffic_multiplier?.toFixed(1) || '1.0'}x)
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-400">Effective Speed:</span>
                    <span className="font-mono text-cyan-300">
                      {mod?.effective_speed_kph?.toFixed(1) || selectedEdge.base_speed_kph} km/h
                    </span>
                  </div>

                  {/* Direct One-Click Closure Action Controls */}
                  <div className="pt-2 border-t border-slate-800/60 space-y-2">
                    <button
                      onClick={() => applyClosure([selectedEdge.id], !isBlocked, bothDirectionsClosure)}
                      disabled={isLoadingScenario}
                      className={`w-full py-1.5 px-2.5 rounded-lg text-xs font-bold transition-all shadow-md flex items-center justify-center gap-1.5 ${
                        isBlocked
                          ? 'bg-emerald-600 hover:bg-emerald-500 text-white shadow-emerald-950/40'
                          : 'bg-red-600 hover:bg-red-500 text-white shadow-red-950/40'
                      }`}
                    >
                      {isBlocked ? (
                        <>
                          <Unlock className="w-3.5 h-3.5" /> Re-Open Road Segment
                        </>
                      ) : (
                        <>
                          <Lock className="w-3.5 h-3.5" /> Block This Road Segment
                        </>
                      )}
                    </button>

                    {/* Both directions checkbox */}
                    <label className="flex items-center gap-1.5 text-[10px] text-slate-400 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={bothDirectionsClosure}
                        onChange={(e) => setBothDirectionsClosure(e.target.checked)}
                        className="rounded border-slate-700 bg-slate-950 text-red-600 focus:ring-red-500"
                      />
                      <span>Apply to both directions (forward & reverse)</span>
                    </label>

                    {/* Add/remove from multi-selection */}
                    <button
                      onClick={() => toggleSelectedEdge(selectedEdge.id)}
                      className={`w-full py-1 px-2 rounded text-[11px] font-semibold transition-all flex items-center justify-center gap-1 border ${
                        isSelected
                          ? 'bg-amber-500/20 text-amber-300 border-amber-500/40 hover:bg-amber-500/30'
                          : 'bg-slate-800 text-slate-300 border-slate-700 hover:bg-slate-700 hover:text-white'
                      }`}
                    >
                      <MousePointerClick className="w-3 h-3" />
                      {isSelected ? 'Remove from Selection' : 'Add to Multi-Selection'}
                    </button>

                    {/* If multiple edges selected, offer batch block/unblock right here */}
                    {selectedEdgeIds.length > 1 && (
                      <div className="pt-1.5 border-t border-slate-800/60 flex items-center gap-1.5">
                        <button
                          onClick={() => applyClosure([], true, bothDirectionsClosure)}
                          disabled={isLoadingScenario}
                          className="flex-1 py-1 bg-red-600 hover:bg-red-500 text-white rounded text-[10px] font-bold flex items-center justify-center gap-1 shadow"
                        >
                          <Lock className="w-3 h-3" /> Block All ({selectedEdgeIds.length})
                        </button>
                        <button
                          onClick={() => applyClosure([], false, bothDirectionsClosure)}
                          disabled={isLoadingScenario}
                          className="flex-1 py-1 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded text-[10px] font-semibold flex items-center justify-center gap-1"
                        >
                          <Unlock className="w-3 h-3 text-slate-400" /> Unblock All
                        </button>
                      </div>
                    )}
                  </div>
                </div>
              );
            })()}
          </div>
        )}
      </div>
    </div>
  );
};
