import React, { useEffect, useRef, useState } from 'react';
import cytoscape, { Core, NodeSingular, EdgeSingular } from 'cytoscape';
import { useVisualizerStore } from '../../stores/visualizerStore';
import { NodeData, GeoJSONFeatureCollection } from '../../types';
import {
  ZoomIn,
  ZoomOut,
  Maximize2,
  Crosshair,
  Share2
} from 'lucide-react';

interface CytoscapeGraphViewProps {
  allNodes?: NodeData[];
  geojsonData?: GeoJSONFeatureCollection | null;
  heightClass?: string;
}

export const CytoscapeGraphView: React.FC<CytoscapeGraphViewProps> = ({
  allNodes: propNodes,
  geojsonData: propGeojson,
  heightClass = 'h-[560px] lg:h-full',
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const cyRef = useRef<Core | null>(null);

  const {
    allNodes: storeNodes,
    geojsonData: storeGeojson,
    source,
    destination,
    activeNodeId,
    discoveredNodeIds,
    expandedNodeIds,
    exploredEdgeIds,
    finalPathNodeIds,
    finalPathEdgeIds,
    result,
    scenarioState,
    selectedEdgeIds,
    comparisonOverlay,
  } = useVisualizerStore();

  const allNodes = propNodes && propNodes.length > 0 ? propNodes : storeNodes;
  const geojsonData = propGeojson || storeGeojson;

  const [selectedElementInfo, setSelectedElementInfo] = useState<{
    type: 'node' | 'edge';
    id: string;
    details: Record<string, any>;
  } | null>(null);

  // Initialize Cytoscape Instance once container mounts
  useEffect(() => {
    if (!containerRef.current) return;

    const cy = cytoscape({
      container: containerRef.current,
      style: [
        {
          selector: 'node',
          style: {
            'background-color': '#334155', // Slate 700 default
            'width': 12,
            'height': 12,
            'label': 'data(label)',
            'font-size': '8px',
            'color': '#94a3b8',
            'text-valign': 'top',
            'text-margin-y': -4,
            'border-width': 1.5,
            'border-color': '#1e293b',
          },
        },
        {
          selector: 'edge',
          style: {
            'width': 1.5,
            'line-color': '#334155', // Slate 700
            'curve-style': 'bezier', // Supports parallel edges
            'target-arrow-shape': 'triangle',
            'target-arrow-color': '#334155',
            'arrow-scale': 0.8,
            'opacity': 0.6,
          },
        },
        // Source node styling
        {
          selector: '.source-node',
          style: {
            'background-color': '#2563eb', // Royal Blue
            'border-color': '#93c5fd',
            'border-width': 3,
            'width': 22,
            'height': 22,
            'z-index': 100,
          },
        },
        // Destination node styling
        {
          selector: '.dest-node',
          style: {
            'background-color': '#dc2626', // Crimson Red
            'border-color': '#fca5a5',
            'border-width': 3,
            'width': 22,
            'height': 22,
            'z-index': 100,
          },
        },
        // Discovered / frontier nodes
        {
          selector: '.discovered-node',
          style: {
            'background-color': '#06b6d4', // Cyan 500
            'border-color': '#67e8f9',
            'border-width': 2,
            'width': 16,
            'height': 16,
            'z-index': 50,
          },
        },
        // Expanded nodes
        {
          selector: '.expanded-node',
          style: {
            'background-color': '#f59e0b', // Amber 500
            'border-color': '#fde68a',
            'border-width': 2,
            'width': 16,
            'height': 16,
            'z-index': 60,
          },
        },
        // Active / currently evaluated node
        {
          selector: '.active-node',
          style: {
            'background-color': '#facc15', // Bright Yellow
            'border-color': '#ffffff',
            'border-width': 4,
            'width': 26,
            'height': 26,
            'z-index': 200,
          },
        },
        // Explored edges during search
        {
          selector: '.explored-edge',
          style: {
            'line-color': '#22d3ee', // Cyan 400
            'target-arrow-color': '#22d3ee',
            'width': 2.5,
            'opacity': 0.9,
            'z-index': 40,
          },
        },
        // Final Solution Path Nodes
        {
          selector: '.final-path-node',
          style: {
            'background-color': '#10b981', // Vivid Emerald
            'border-color': '#a7f3d0',
            'border-width': 3,
            'width': 20,
            'height': 20,
            'z-index': 150,
          },
        },
        // Final Solution Path Edges
        {
          selector: '.final-path-edge',
          style: {
            'line-color': '#10b981', // Emerald 500
            'target-arrow-color': '#10b981',
            'width': 4.5,
            'opacity': 1,
            'z-index': 120,
          },
        },
        // Environmental Constraints: Blocked Road Segments
        {
          selector: '.blocked-edge',
          style: {
            'line-color': '#dc2626', // Crimson Red
            'line-style': 'dashed',
            'target-arrow-color': '#dc2626',
            'width': 3.5,
            'opacity': 1,
            'z-index': 110,
          },
        },
        // Traffic: Severe Congestion (4.0x)
        {
          selector: '.traffic-severe',
          style: {
            'line-color': '#ef4444',
            'target-arrow-color': '#ef4444',
            'width': 3,
            'opacity': 0.9,
            'z-index': 80,
          },
        },
        // Traffic: Heavy Congestion (2.5x)
        {
          selector: '.traffic-heavy',
          style: {
            'line-color': '#f97316',
            'target-arrow-color': '#f97316',
            'width': 2.6,
            'opacity': 0.85,
            'z-index': 70,
          },
        },
        // Traffic: Moderate Congestion (1.5x)
        {
          selector: '.traffic-moderate',
          style: {
            'line-color': '#eab308',
            'target-arrow-color': '#eab308',
            'width': 2.2,
            'opacity': 0.8,
            'z-index': 60,
          },
        },
        // User Selected Road in Road Selection Mode
        {
          selector: '.selected-edge',
          style: {
            'line-color': '#facc15',
            'target-arrow-color': '#facc15',
            'width': 4.5,
            'opacity': 1,
            'z-index': 130,
          },
        },
        // Comparison Overlay: Shared Common Edge
        {
          selector: '.comparison-common-edge',
          style: {
            'line-color': '#06b6d4',
            'target-arrow-color': '#06b6d4',
            'width': 4.5,
            'opacity': 1,
            'z-index': 115,
          },
        },
        // Comparison Overlay: Removed Original Edge (Baseline Only)
        {
          selector: '.comparison-removed-edge',
          style: {
            'line-color': '#3b82f6',
            'target-arrow-color': '#3b82f6',
            'line-style': 'dashed',
            'line-dash-pattern': [6, 4],
            'width': 4.0,
            'opacity': 0.95,
            'z-index': 110,
          },
        },
        // Comparison Overlay: Added Detour Edge (Replanned Only)
        {
          selector: '.comparison-detour-edge',
          style: {
            'line-color': '#10b981',
            'target-arrow-color': '#10b981',
            'width': 5.0,
            'opacity': 1,
            'z-index': 120,
          },
        },
        // Comparison Overlay: Shared Node
        {
          selector: '.comparison-shared-node',
          style: {
            'background-color': '#06b6d4',
            'border-color': '#ffffff',
            'border-width': 2,
            'width': 16,
            'height': 16,
            'z-index': 115,
          },
        },
      ],
      layout: {
        name: 'preset',
      },
      wheelSensitivity: 0.2,
      minZoom: 0.1,
      maxZoom: 5.0,
    });

    cy.on('tap', 'node', (evt) => {
      const node = evt.target as NodeSingular;
      setSelectedElementInfo({
        type: 'node',
        id: node.id(),
        details: node.data(),
      });
    });

    cy.on('tap', 'edge', (evt) => {
      const edge = evt.target as EdgeSingular;
      setSelectedElementInfo({
        type: 'edge',
        id: edge.id(),
        details: edge.data(),
      });
    });

    cy.on('tap', (evt) => {
      if (evt.target === cy) {
        setSelectedElementInfo(null);
      }
    });

    cyRef.current = cy;

    const handleResize = () => {
      if (cyRef.current) {
        cyRef.current.resize();
      }
    };
    window.addEventListener('resize', handleResize);

    const resizeObserver = new ResizeObserver(() => {
      if (cyRef.current) {
        cyRef.current.resize();
      }
    });
    if (containerRef.current) {
      resizeObserver.observe(containerRef.current);
    }

    return () => {
      window.removeEventListener('resize', handleResize);
      resizeObserver.disconnect();
      cy.destroy();
      cyRef.current = null;
    };
  }, []);

  // Populate Cytoscape Graph Elements from Dhanmondi road data
  useEffect(() => {
    const cy = cyRef.current;
    if (!cy || !geojsonData) return;

    // Filter relevant nodes and edges:
    // If a search result exists, include all nodes touched by the search + corridor
    const activeNodes = new Set<number>();

    if (source) activeNodes.add(source.snappedNodeId);
    if (destination) activeNodes.add(destination.snappedNodeId);

    if (result && result.events) {
      result.events.forEach((ev) => {
        if (ev.node_id) activeNodes.add(ev.node_id);
      });
      if (result.node_path) {
        result.node_path.forEach((id) => activeNodes.add(id));
      }
    }

    // Include primary corridor / sample nodes if few
    if (activeNodes.size < 60 && allNodes.length > 0) {
      allNodes.slice(0, 150).forEach((n) => activeNodes.add(n.id));
    }

    // Build node map lookup for coordinates
    const nodeCoords = new Map<number, { lat: number; lon: number }>();
    allNodes.forEach((n) => nodeCoords.set(n.id, { lat: n.lat, lon: n.lon }));

    // Extract elements
    const elements: cytoscape.ElementDefinition[] = [];

    // Calculate bounding box of active nodes to normalize positions
    let minLat = 90, maxLat = -90, minLon = 180, maxLon = -180;
    activeNodes.forEach((id) => {
      const coord = nodeCoords.get(id);
      if (coord) {
        minLat = Math.min(minLat, coord.lat);
        maxLat = Math.max(maxLat, coord.lat);
        minLon = Math.min(minLon, coord.lon);
        maxLon = Math.max(maxLon, coord.lon);
      }
    });

    const spanLat = maxLat - minLat || 0.01;
    const spanLon = maxLon - minLon || 0.01;

    activeNodes.forEach((id) => {
      const coord = nodeCoords.get(id);
      const lat = coord ? coord.lat : 23.7461;
      const lon = coord ? coord.lon : 90.3742;

      // Project into planar canvas coordinates (inverted Y for screen coordinates)
      const posX = ((lon - minLon) / spanLon) * 1200;
      const posY = (1.0 - (lat - minLat) / spanLat) * 900;

      elements.push({
        group: 'nodes',
        data: {
          id: String(id),
          label: `#${id}`,
          lat,
          lon,
        },
        position: { x: posX, y: posY },
      });
    });

    // Add edges that connect active nodes
    const addedEdgeIds = new Set<string>();
    geojsonData.features.forEach((feat) => {
      const props = feat.properties;
      const u = props.u;
      const v = props.v;
      const edgeId = props.id;

      if (activeNodes.has(u) && activeNodes.has(v) && !addedEdgeIds.has(edgeId)) {
        addedEdgeIds.add(edgeId);
        elements.push({
          group: 'edges',
          data: {
            id: edgeId,
            source: String(u),
            target: String(v),
            name: props.name,
            length: props.length,
            road_type: props.road_type,
            oneway: props.oneway,
          },
        });
      }
    });

    cy.elements().remove();
    cy.add(elements);
    cy.fit(undefined, 30);
  }, [allNodes, geojsonData, source?.snappedNodeId, destination?.snappedNodeId, result]);

  // Synchronize visual state classes with current playback step at 60 FPS
  useEffect(() => {
    const cy = cyRef.current;
    if (!cy) return;

    cy.batch(() => {
      // Reset all classes
      cy.nodes().removeClass('source-node dest-node discovered-node expanded-node active-node final-path-node comparison-shared-node');
      cy.edges().removeClass('explored-edge final-path-edge blocked-edge traffic-severe traffic-heavy traffic-moderate selected-edge comparison-common-edge comparison-removed-edge comparison-detour-edge');

      // Environmental Scenarios (Blocked roads & Congestion)
      if (scenarioState?.modified_edges) {
        Object.values(scenarioState.modified_edges).forEach((mod) => {
          const edgeEl = cy.$id(mod.edge_id);
          if (edgeEl.length > 0) {
            if (mod.is_blocked) {
              edgeEl.addClass('blocked-edge');
            } else if (mod.traffic_level === 'SEVERE' || mod.traffic_multiplier >= 3.5) {
              edgeEl.addClass('traffic-severe');
            } else if (mod.traffic_level === 'HEAVY' || mod.traffic_multiplier >= 2.0) {
              edgeEl.addClass('traffic-heavy');
            } else if (mod.traffic_level === 'MODERATE' || mod.traffic_multiplier >= 1.3) {
              edgeEl.addClass('traffic-moderate');
            }
          }
        });
      }

      // User selected edges in Road Selection Mode
      selectedEdgeIds.forEach((eid) => {
        cy.$id(eid).addClass('selected-edge');
      });

      // 0. Comparison Overlay Mode (Before vs. After Replanned Route)
      if (comparisonOverlay) {
        const { viewFilter, commonEdgeIds, removedEdgeIds, addedDetourEdgeIds } = comparisonOverlay;

        if (viewFilter === 'BOTH') {
          commonEdgeIds.forEach((eid) => cy.$id(eid).addClass('comparison-common-edge'));
          removedEdgeIds.forEach((eid) => cy.$id(eid).addClass('comparison-removed-edge'));
          addedDetourEdgeIds.forEach((eid) => cy.$id(eid).addClass('comparison-detour-edge'));
        } else if (viewFilter === 'ORIGINAL') {
          commonEdgeIds.forEach((eid) => cy.$id(eid).addClass('comparison-removed-edge'));
          removedEdgeIds.forEach((eid) => cy.$id(eid).addClass('comparison-removed-edge'));
        } else if (viewFilter === 'UPDATED') {
          commonEdgeIds.forEach((eid) => cy.$id(eid).addClass('comparison-detour-edge'));
          addedDetourEdgeIds.forEach((eid) => cy.$id(eid).addClass('comparison-detour-edge'));
        } else if (viewFilter === 'CHANGED_ONLY') {
          removedEdgeIds.forEach((eid) => cy.$id(eid).addClass('comparison-removed-edge'));
          addedDetourEdgeIds.forEach((eid) => cy.$id(eid).addClass('comparison-detour-edge'));
        }
      }

      // 1. Discovered nodes
      discoveredNodeIds.forEach((id) => {
        cy.$id(String(id)).addClass('discovered-node');
      });

      // 2. Expanded nodes
      expandedNodeIds.forEach((id) => {
        cy.$id(String(id)).addClass('expanded-node');
      });

      // 3. Explored edges
      exploredEdgeIds.forEach((edgeId) => {
        cy.$id(edgeId).addClass('explored-edge');
      });

      // 4. Source & Destination
      if (source) {
        cy.$id(String(source.snappedNodeId)).addClass('source-node');
      }
      if (destination) {
        cy.$id(String(destination.snappedNodeId)).addClass('dest-node');
      }

      // 5. Final Path (when not in comparison mode)
      if (!comparisonOverlay) {
        finalPathNodeIds.forEach((id) => {
          cy.$id(String(id)).addClass('final-path-node');
        });
        finalPathEdgeIds.forEach((edgeId) => {
          cy.$id(edgeId).addClass('final-path-edge');
        });
      }

      // 6. Active Node (pulsing highlight)
      if (activeNodeId) {
        cy.$id(String(activeNodeId)).addClass('active-node');
      }
    });
  }, [
    activeNodeId,
    discoveredNodeIds,
    expandedNodeIds,
    exploredEdgeIds,
    finalPathNodeIds,
    finalPathEdgeIds,
    source,
    destination,
    scenarioState,
    selectedEdgeIds,
    comparisonOverlay,
  ]);

  // Interactive controls
  const handleZoomIn = () => cyRef.current && cyRef.current.zoom(cyRef.current.zoom() * 1.25);
  const handleZoomOut = () => cyRef.current && cyRef.current.zoom(cyRef.current.zoom() * 0.8);
  const handleFit = () => cyRef.current && cyRef.current.fit(undefined, 30);
  const handleCenterActive = () => {
    if (!cyRef.current || !activeNodeId) return;
    const node = cyRef.current.$id(String(activeNodeId));
    if (node.length > 0) {
      cyRef.current.center(node);
      cyRef.current.zoom(1.5);
    }
  };

  return (
    <div className={`bg-slate-950 rounded-2xl border border-slate-800 overflow-hidden relative shadow-2xl ${heightClass} flex flex-col`}>
      {/* Top Overlay Bar */}
      <div className="absolute top-3 left-3 z-10 bg-slate-900/90 backdrop-blur-md px-3 py-1.5 rounded-xl border border-slate-800 text-xs font-semibold text-slate-300 flex items-center gap-2 shadow-lg">
        <Share2 className="w-3.5 h-3.5 text-blue-400" />
        <span>Mode 2: Abstract Directed Graph View</span>
        <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-blue-500/10 text-blue-400 border border-blue-500/20">
          Cytoscape.js
        </span>
      </div>

      {/* Floating Toolbar Controls */}
      <div className="absolute top-3 right-3 z-10 flex items-center gap-1.5 bg-slate-900/90 backdrop-blur-md p-1 rounded-xl border border-slate-800 shadow-lg">
        <button
          onClick={handleZoomIn}
          className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-all"
          title="Zoom In"
        >
          <ZoomIn className="w-4 h-4" />
        </button>
        <button
          onClick={handleZoomOut}
          className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-all"
          title="Zoom Out"
        >
          <ZoomOut className="w-4 h-4" />
        </button>
        <button
          onClick={handleFit}
          className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-all"
          title="Fit to Screen"
        >
          <Maximize2 className="w-4 h-4" />
        </button>
        <button
          onClick={handleCenterActive}
          disabled={!activeNodeId}
          className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 disabled:opacity-40 transition-all"
          title="Center on Active Node"
        >
          <Crosshair className="w-4 h-4 text-amber-400" />
        </button>
      </div>

      {/* Cytoscape Canvas Container */}
      <div ref={containerRef} className="w-full flex-1" style={{ background: '#090d16' }} />

      {/* Element Inspector Overlay (bottom-left) */}
      {selectedElementInfo && (
        <div className="absolute bottom-3 left-3 z-10 max-w-xs bg-slate-900/95 backdrop-blur-md p-3 rounded-xl border border-slate-800 text-xs shadow-2xl space-y-1">
          <div className="flex items-center justify-between font-bold text-white">
            <span className="uppercase text-[10px] text-blue-400">
              Selected {selectedElementInfo.type}
            </span>
            <span className="font-mono text-slate-300">#{selectedElementInfo.id}</span>
          </div>
          {selectedElementInfo.type === 'node' ? (
            <p className="text-[11px] text-slate-400 font-mono">
              GPS: {selectedElementInfo.details.lat?.toFixed(5)}, {selectedElementInfo.details.lon?.toFixed(5)}
            </p>
          ) : (
            <div className="text-[11px] text-slate-400 space-y-0.5">
              <p className="font-bold text-slate-200 truncate">{selectedElementInfo.details.name || 'Unnamed Road'}</p>
              <p>Length: {selectedElementInfo.details.length} m</p>
              <p>One-way: {selectedElementInfo.details.oneway ? 'Yes' : 'No'}</p>
            </div>
          )}
        </div>
      )}

      {/* Bottom Graph Legend */}
      <div className="absolute bottom-3 right-3 z-10 bg-slate-900/90 backdrop-blur-md px-3 py-2 rounded-xl border border-slate-800 text-[10px] shadow-lg flex items-center gap-3">
        <div className="flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full bg-blue-600 border border-blue-300"></span>
          <span className="text-slate-300">Source</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full bg-red-600 border border-red-300"></span>
          <span className="text-slate-300">Dest</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full bg-cyan-400"></span>
          <span className="text-slate-300">Discovered</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full bg-amber-400"></span>
          <span className="text-slate-300">Expanded</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-full bg-emerald-400"></span>
          <span className="text-slate-300">Final Path</span>
        </div>
      </div>
    </div>
  );
};
