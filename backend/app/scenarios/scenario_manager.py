import math
import uuid
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from app.core.graph_engine import RoadGraphEngine, graph_engine
from app.scenarios.scenario_models import (
    TrafficLevel,
    DEFAULT_TRAFFIC_MULTIPLIERS,
    BoundingBox,
    PresetScenarioInfo
)

class ScenarioManager:
    """
    Academic Environmental Simulation Engine managing dynamic traffic multipliers,
    road closures, versioned history stacks, and deterministic scenario presets
    for the Dhanmondi OpenStreetMap road network.
    """
    _instance: Optional["ScenarioManager"] = None

    def __init__(self, engine: RoadGraphEngine = graph_engine):
        self.engine = engine
        self.scenario_id: str = f"scn_{uuid.uuid4().hex[:8]}"
        self.version: int = 0
        self.active_preset: Optional[str] = None
        self.multipliers_config: Dict[TrafficLevel, float] = DEFAULT_TRAFFIC_MULTIPLIERS.copy()
        
        # In-memory tracking of currently mutated edges:
        # edge_id -> { edge_id, traffic_level, traffic_multiplier, is_blocked, effective_speed_kph, base_speed_kph, length }
        self.modified_edges: Dict[str, Dict[str, Any]] = {}
        
        # Revision history stack for reversible timeline navigation
        self.history_stack: List[Dict[str, Any]] = []
        
        # Initialize initial baseline revision
        self._record_revision("Initial Baseline Network (Free Flow, 0 Closures)")

    @classmethod
    def get_instance(cls) -> "ScenarioManager":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _ensure_graph_ready(self):
        if not self.engine.is_ready:
            self.engine.initialize()

    def _record_revision(self, description: str):
        """Creates a snapshot revision in the versioned history stack."""
        blocked_count = sum(1 for m in self.modified_edges.values() if m.get("is_blocked", False))
        snapshot = {
            eid: {
                "traffic_multiplier": m.get("traffic_multiplier", 1.0),
                "traffic_level": m.get("traffic_level", TrafficLevel.FREE_FLOW.value),
                "is_blocked": m.get("is_blocked", False)
            }
            for eid, m in self.modified_edges.items()
        }
        revision = {
            "version": self.version,
            "scenario_id": self.scenario_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "description": description,
            "changed_edges_count": len(self.modified_edges),
            "blocked_edges_count": blocked_count,
            "snapshot": snapshot
        }
        self.history_stack.append(revision)
        # Keep maximum 50 revisions
        if len(self.history_stack) > 50:
            self.history_stack.pop(0)

    def get_current_state(self) -> Dict[str, Any]:
        """Returns the current scenario metadata, version, and modified edges."""
        self._ensure_graph_ready()
        blocked_count = sum(1 for m in self.modified_edges.values() if m.get("is_blocked", False))
        return {
            "scenario_id": self.scenario_id,
            "version": self.version,
            "active_preset": self.active_preset,
            "modified_edges_count": len(self.modified_edges),
            "blocked_edges_count": blocked_count,
            "modified_edges": self.modified_edges,
            "multipliers_config": {k.value: v for k, v in self.multipliers_config.items()}
        }

    def get_history(self) -> List[Dict[str, Any]]:
        """Returns list of revision metadata from the history stack."""
        return [
            {
                "version": r["version"],
                "scenario_id": r["scenario_id"],
                "timestamp": r["timestamp"],
                "description": r["description"],
                "changed_edges_count": r["changed_edges_count"],
                "blocked_edges_count": r["blocked_edges_count"]
            }
            for r in self.history_stack
        ]

    def _find_edges_in_bbox(self, bbox: BoundingBox) -> List[str]:
        """Finds all edge IDs with endpoints or geometry within bounding box."""
        matched_edges = []
        for edge_id, edge in self.engine.edges_dict.items():
            u_node = self.engine.get_node(edge["u"])
            v_node = self.engine.get_node(edge["v"])
            if not u_node or not v_node:
                continue
            u_lat, u_lon = u_node["lat"], u_node["lon"]
            v_lat, v_lon = v_node["lat"], v_node["lon"]

            if (bbox.min_lat <= u_lat <= bbox.max_lat and bbox.min_lon <= u_lon <= bbox.max_lon) or \
               (bbox.min_lat <= v_lat <= bbox.max_lat and bbox.min_lon <= v_lon <= bbox.max_lon):
                matched_edges.append(edge_id)
        return matched_edges

    def _find_edges_by_road_names(self, road_names: List[str]) -> List[str]:
        """Finds edge IDs whose name or highway classification matches query keywords."""
        matched = []
        queries = [q.lower().strip() for q in road_names if q.strip()]
        for edge_id, edge in self.engine.edges_dict.items():
            name = str(edge.get("name", "")).lower()
            road_type = str(edge.get("road_type", "")).lower()
            if any(q in name or q in road_type for q in queries):
                matched.append(edge_id)
        return matched

    def apply_traffic(
        self,
        edge_ids: Optional[List[str]] = None,
        traffic_level: Optional[TrafficLevel] = None,
        custom_multiplier: Optional[float] = None,
        area_bbox: Optional[BoundingBox] = None,
        road_names: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Dynamically applies traffic congestion multipliers to specified road segments or areas.
        Updates effective travel speeds and travel times while preserving distance invariance.
        """
        self._ensure_graph_ready()

        # Determine multiplier
        if custom_multiplier is not None and custom_multiplier >= 1.0:
            multiplier = float(custom_multiplier)
            level_str = "CUSTOM"
        elif traffic_level is not None:
            multiplier = float(self.multipliers_config.get(traffic_level, 1.0))
            level_str = traffic_level.value
        else:
            multiplier = 1.0
            level_str = TrafficLevel.FREE_FLOW.value

        # Collect target edge IDs
        targets: set = set()
        if edge_ids:
            targets.update([eid for eid in edge_ids if eid in self.engine.edges_dict])
        if area_bbox:
            targets.update(self._find_edges_in_bbox(area_bbox))
        if road_names:
            targets.update(self._find_edges_by_road_names(road_names))

        if not targets:
            if not edge_ids and not area_bbox and not road_names:
                # When no specific filters or segments are passed, apply network-wide to all roads
                targets.update(self.engine.edges_dict.keys())
            else:
                return {
                    "success": False,
                    "message": "No matching road segments found to update traffic.",
                    "updated_count": 0,
                    "current_state": self.get_current_state()
                }

        # Apply mutations in-place to graph_engine
        for edge_id in targets:
            edge = self.engine.edges_dict[edge_id]
            base_speed_kph = float(edge.get("base_speed_kph", 20.0))
            if base_speed_kph <= 0:
                base_speed_kph = 20.0

            effective_speed_kph = round(base_speed_kph / multiplier, 2)
            length_m = float(edge.get("length", 0.0))
            effective_speed_mps = max((effective_speed_kph / 3.6), 0.1)
            effective_travel_time = round(length_m / effective_speed_mps, 2)

            edge["traffic_multiplier"] = multiplier
            edge["traffic_level"] = level_str
            edge["effective_speed_kph"] = effective_speed_kph
            edge["effective_travel_time"] = effective_travel_time

            # Update tracking record
            is_blocked = edge.get("is_blocked", False)
            if multiplier == 1.0 and not is_blocked:
                # Returned to baseline
                self.modified_edges.pop(edge_id, None)
            else:
                self.modified_edges[edge_id] = {
                    "edge_id": edge_id,
                    "u": edge["u"],
                    "v": edge["v"],
                    "name": edge.get("name", "Unnamed Road"),
                    "road_type": edge.get("road_type", "residential"),
                    "traffic_level": level_str,
                    "traffic_multiplier": multiplier,
                    "is_blocked": is_blocked,
                    "base_speed_kph": base_speed_kph,
                    "effective_speed_kph": effective_speed_kph,
                    "length": length_m
                }

        self.version += 1
        self.active_preset = None
        desc = f"Traffic updated: {level_str} ({multiplier}x) applied to {len(targets)} edge(s)"
        self._record_revision(desc)

        return {
            "success": True,
            "message": desc,
            "updated_count": len(targets),
            "current_state": self.get_current_state()
        }

    def apply_closure(
        self,
        edge_ids: List[str],
        is_blocked: bool = True,
        both_directions: bool = False
    ) -> Dict[str, Any]:
        """
        Dynamically blocks or unblocks directed road segments.
        Preserves one-way constraints unless both_directions is explicitly requested.
        """
        self._ensure_graph_ready()

        target_edges: set = set()
        for eid in edge_ids:
            if eid in self.engine.edges_dict:
                target_edges.add(eid)
                if both_directions:
                    edge = self.engine.edges_dict[eid]
                    u, v = edge["u"], edge["v"]
                    # Find any reverse edges from v to u
                    rev_edges = self.engine.parallel_edges_map.get((v, u), [])
                    for rev in rev_edges:
                        target_edges.add(rev["id"])

        if not target_edges:
            return {
                "success": False,
                "message": "No matching road segments found for closure.",
                "updated_count": 0,
                "current_state": self.get_current_state()
            }

        for edge_id in target_edges:
            edge = self.engine.edges_dict[edge_id]
            edge["is_blocked"] = is_blocked

            mult = float(edge.get("traffic_multiplier", 1.0))
            if not is_blocked and mult == 1.0:
                self.modified_edges.pop(edge_id, None)
            else:
                base_speed_kph = float(edge.get("base_speed_kph", 20.0))
                eff_speed_kph = float(edge.get("effective_speed_kph", base_speed_kph / mult))
                self.modified_edges[edge_id] = {
                    "edge_id": edge_id,
                    "u": edge["u"],
                    "v": edge["v"],
                    "name": edge.get("name", "Unnamed Road"),
                    "road_type": edge.get("road_type", "residential"),
                    "traffic_level": edge.get("traffic_level", TrafficLevel.FREE_FLOW.value),
                    "traffic_multiplier": mult,
                    "is_blocked": is_blocked,
                    "base_speed_kph": base_speed_kph,
                    "effective_speed_kph": eff_speed_kph,
                    "length": float(edge.get("length", 0.0))
                }

        self.version += 1
        self.active_preset = None
        action_str = "Blocked" if is_blocked else "Unblocked"
        desc = f"{action_str} {len(target_edges)} edge(s) (both_directions={both_directions})"
        self._record_revision(desc)

        return {
            "success": True,
            "message": desc,
            "updated_count": len(target_edges),
            "current_state": self.get_current_state()
        }

    @staticmethod
    def _haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Computes great-circle distance in meters between two WGS84 coordinates."""
        earth_radius_m = 6371000.0
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        d_phi = math.radians(lat2 - lat1)
        d_lam = math.radians(lon2 - lon1)
        a = math.sin(d_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2.0) ** 2
        return 2.0 * earth_radius_m * math.asin(math.sqrt(min(1.0, a)))

    def _sync_modified_edge_record(self, edge_id: str):
        """Synchronizes modified_edges metadata dictionary with live graph edge attributes."""
        edge = self.engine.edges_dict[edge_id]
        mult = float(edge.get("traffic_multiplier", 1.0))
        is_blocked = bool(edge.get("is_blocked", False))
        if not is_blocked and mult == 1.0:
            self.modified_edges.pop(edge_id, None)
            return
        base_speed_kph = float(edge.get("base_speed_kph", 20.0)) or 20.0
        eff_speed_kph = float(edge.get("effective_speed_kph", round(base_speed_kph / mult, 2)))
        self.modified_edges[edge_id] = {
            "edge_id": edge_id,
            "u": edge["u"],
            "v": edge["v"],
            "name": edge.get("name", "Unnamed Road"),
            "road_type": edge.get("road_type", "residential"),
            "traffic_level": edge.get("traffic_level", TrafficLevel.FREE_FLOW.value),
            "traffic_multiplier": mult,
            "is_blocked": is_blocked,
            "base_speed_kph": base_speed_kph,
            "effective_speed_kph": eff_speed_kph,
            "length": float(edge.get("length", 0.0))
        }

    def _apply_waterlogging_zones(
        self,
        center_lat: float,
        center_lon: float,
        core_radius_meters: float = 120.0,
        buffer_radius_meters: float = 300.0,
        buffer_traffic_level: TrafficLevel = TrafficLevel.HEAVY
    ) -> Tuple[int, int]:
        """
        Applies localized heavy-rain waterlogging around (center_lat, center_lon):
        - Core flood zone (<= core_radius_meters): edges submerged & blocked (both directions).
        - Outer spillover buffer (<= buffer_radius_meters): traffic slowed by rain runoff & detours.
        Returns (blocked_edges_added, slowed_edges_updated).
        """
        effective_buffer = max(buffer_radius_meters, core_radius_meters)
        buffer_mult = float(self.multipliers_config.get(buffer_traffic_level, 2.5))
        core_edges = []
        buffer_edges = []

        for edge_id, edge in self.engine.edges_dict.items():
            u_node = self.engine.get_node(edge["u"])
            v_node = self.engine.get_node(edge["v"])
            if not u_node or not v_node:
                continue
            mid_lat = (u_node["lat"] + v_node["lat"]) / 2.0
            mid_lon = (u_node["lon"] + v_node["lon"]) / 2.0
            dist = min(
                self._haversine_meters(center_lat, center_lon, u_node["lat"], u_node["lon"]),
                self._haversine_meters(center_lat, center_lon, v_node["lat"], v_node["lon"]),
                self._haversine_meters(center_lat, center_lon, mid_lat, mid_lon),
            )
            if dist <= core_radius_meters:
                core_edges.append(edge_id)
            elif dist <= effective_buffer:
                buffer_edges.append(edge_id)

        for eid in core_edges:
            edge = self.engine.edges_dict[eid]
            edge["is_blocked"] = True
            self._sync_modified_edge_record(eid)

        slowed_count = 0
        for eid in buffer_edges:
            edge = self.engine.edges_dict[eid]
            if edge.get("is_blocked", False):
                continue
            current_mult = float(edge.get("traffic_multiplier", 1.0))
            if buffer_mult > current_mult:
                base_speed = float(edge.get("base_speed_kph", 20.0)) or 20.0
                eff_speed = round(base_speed / buffer_mult, 2)
                length_m = float(edge.get("length", 0.0))
                edge["traffic_multiplier"] = buffer_mult
                edge["traffic_level"] = buffer_traffic_level.value
                edge["effective_speed_kph"] = eff_speed
                edge["effective_travel_time"] = round(length_m / max(eff_speed / 3.6, 0.1), 2)
                self._sync_modified_edge_record(eid)
                slowed_count += 1

        return len(core_edges), slowed_count

    def apply_waterlogging(
        self,
        center_lat: float,
        center_lon: float,
        core_radius_meters: float = 120.0,
        buffer_radius_meters: float = 300.0,
        buffer_traffic_level: TrafficLevel = TrafficLevel.HEAVY
    ) -> Dict[str, Any]:
        """
        Simulates sudden heavy rain waterlogging at a geographic location:
        submerged core roads are blocked and surrounding approach roads suffer heavy congestion.
        """
        self._ensure_graph_ready()
        blocked_count, slowed_count = self._apply_waterlogging_zones(
            center_lat=center_lat,
            center_lon=center_lon,
            core_radius_meters=core_radius_meters,
            buffer_radius_meters=buffer_radius_meters,
            buffer_traffic_level=buffer_traffic_level
        )

        if blocked_count == 0 and slowed_count == 0:
            return {
                "success": False,
                "message": "No road segments found near the selected waterlogging location.",
                "blocked_count": 0,
                "slowed_count": 0,
                "current_state": self.get_current_state()
            }

        self.version += 1
        self.active_preset = None
        desc = (
            f"Heavy rain waterlogging at ({center_lat:.4f}, {center_lon:.4f}): "
            f"{blocked_count} submerged edge(s) blocked, {slowed_count} nearby edge(s) slowed ({buffer_traffic_level.value})"
        )
        self._record_revision(desc)

        return {
            "success": True,
            "message": desc,
            "blocked_count": blocked_count,
            "slowed_count": slowed_count,
            "current_state": self.get_current_state()
        }

    def reset(self, edge_ids: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Resets specified edges or all modified edges back to baseline Free Flow (1.0x) and unblocked.
        """
        self._ensure_graph_ready()

        if edge_ids:
            reset_targets = [eid for eid in edge_ids if eid in self.engine.edges_dict]
        else:
            reset_targets = list(self.modified_edges.keys())

        for edge_id in reset_targets:
            edge = self.engine.edges_dict.get(edge_id)
            if edge:
                base_speed_kph = float(edge.get("base_speed_kph", 20.0))
                edge["traffic_multiplier"] = 1.0
                edge["traffic_level"] = TrafficLevel.FREE_FLOW.value
                edge["is_blocked"] = False
                edge["effective_speed_kph"] = base_speed_kph
                length_m = float(edge.get("length", 0.0))
                speed_mps = max(base_speed_kph / 3.6, 0.1)
                edge["effective_travel_time"] = round(length_m / speed_mps, 2)
            self.modified_edges.pop(edge_id, None)

        if not edge_ids:
            self.active_preset = None

        self.version += 1
        desc = f"Reset {len(reset_targets)} edge(s) to baseline Free Flow"
        self._record_revision(desc)

        return {
            "success": True,
            "message": desc,
            "reset_count": len(reset_targets),
            "current_state": self.get_current_state()
        }

    def restore_version(self, target_version: int) -> Dict[str, Any]:
        """
        Restores the graph state to a previous version from the history stack.
        """
        self._ensure_graph_ready()

        target_rev = next((r for r in self.history_stack if r["version"] == target_version), None)
        if not target_rev:
            return {
                "success": False,
                "message": f"Version {target_version} not found in history stack.",
                "current_state": self.get_current_state()
            }

        # First reset all currently modified edges
        for edge_id in list(self.modified_edges.keys()):
            edge = self.engine.edges_dict.get(edge_id)
            if edge:
                base_speed = float(edge.get("base_speed_kph", 20.0))
                edge["traffic_multiplier"] = 1.0
                edge["traffic_level"] = TrafficLevel.FREE_FLOW.value
                edge["is_blocked"] = False
                edge["effective_speed_kph"] = base_speed
            self.modified_edges.pop(edge_id, None)

        # Apply snapshot from target revision
        snapshot = target_rev.get("snapshot", {})
        for edge_id, s in snapshot.items():
            edge = self.engine.edges_dict.get(edge_id)
            if edge:
                mult = float(s.get("traffic_multiplier", 1.0))
                is_bl = bool(s.get("is_blocked", False))
                lvl = s.get("traffic_level", TrafficLevel.FREE_FLOW.value)
                base_speed = float(edge.get("base_speed_kph", 20.0))
                eff_speed = round(base_speed / mult, 2)

                edge["traffic_multiplier"] = mult
                edge["traffic_level"] = lvl
                edge["is_blocked"] = is_bl
                edge["effective_speed_kph"] = eff_speed

                self.modified_edges[edge_id] = {
                    "edge_id": edge_id,
                    "u": edge["u"],
                    "v": edge["v"],
                    "name": edge.get("name", "Unnamed Road"),
                    "road_type": edge.get("road_type", "residential"),
                    "traffic_level": lvl,
                    "traffic_multiplier": mult,
                    "is_blocked": is_bl,
                    "base_speed_kph": base_speed,
                    "effective_speed_kph": eff_speed,
                    "length": float(edge.get("length", 0.0))
                }

        self.version += 1
        desc = f"Restored network state to Revision v{target_version}"
        self._record_revision(desc)

        return {
            "success": True,
            "message": desc,
            "restored_version": target_version,
            "current_state": self.get_current_state()
        }

    def get_presets(self) -> List[PresetScenarioInfo]:
        """Returns metadata for the 8 deterministic demonstration scenarios."""
        return [
            PresetScenarioInfo(
                id="preset_normal",
                name="1. Normal Traffic",
                description="Baseline conditions. All roads operate at Free Flow (1.0x) with zero closures.",
                traffic_level=TrafficLevel.FREE_FLOW,
                closure_count=0,
                affected_roads=["All Network Roads"]
            ),
            PresetScenarioInfo(
                id="preset_moderate",
                name="2. Moderate Congestion",
                description="Moderate evening congestion (1.5x) on primary corridors: Mirpur Road & Satmasjid Road.",
                traffic_level=TrafficLevel.MODERATE,
                closure_count=0,
                affected_roads=["Mirpur Road", "Satmasjid Road"]
            ),
            PresetScenarioInfo(
                id="preset_heavy",
                name="3. Heavy Congestion",
                description="Heavy peak-hour congestion (2.5x) on Mirpur Road, Satmasjid Road, Road 27, and Road 2.",
                traffic_level=TrafficLevel.HEAVY,
                closure_count=0,
                affected_roads=["Mirpur Road", "Satmasjid Road", "Road 27", "Road 2"]
            ),
            PresetScenarioInfo(
                id="preset_severe",
                name="4. Severe Congestion",
                description="Severe monsoon gridlock (4.0x) spanning the core Dhanmondi grid and arterials.",
                traffic_level=TrafficLevel.SEVERE,
                closure_count=0,
                affected_roads=["Core Dhanmondi Grid", "Major Arterials"]
            ),
            PresetScenarioInfo(
                id="preset_single_closure",
                name="5. Single Road Closure",
                description="Single arterial road closure on Mirpur Road near Dhanmondi 27 junction.",
                traffic_level=None,
                closure_count=1,
                affected_roads=["Mirpur Road (Arterial Link)"]
            ),
            PresetScenarioInfo(
                id="preset_multi_closure",
                name="6. Multiple Closures",
                description="Multiple closures blocking 3 key arterial connectors around Dhanmondi Lake & Satmasjid.",
                traffic_level=None,
                closure_count=3,
                affected_roads=["Mirpur Road", "Satmasjid Connector", "Lake Arterial"]
            ),
            PresetScenarioInfo(
                id="preset_combined",
                name="7. Combined Congestion & Closures",
                description="Critical corridor closures combined with Heavy congestion (2.5x) on bypass routes.",
                traffic_level=TrafficLevel.HEAVY,
                closure_count=2,
                affected_roads=["Mirpur Arterial (Closed)", "Satmasjid Bypass (2.5x)"]
            ),
            PresetScenarioInfo(
                id="preset_disconnection",
                name="8. No-Route Disconnection",
                description="Total perimeter barrier around test source node (12633560757), testing graceful no-path failure across all algorithms.",
                traffic_level=None,
                closure_count=4,
                affected_roads=["Source Node Outgoing Segments"]
            ),
            PresetScenarioInfo(
                id="preset_waterlogging",
                name="9. Heavy Rain & Waterlogging",
                description="Sudden monsoon waterlogging near central Dhanmondi (Lake/Road 8A-15A): core submerged roads blocked (both ways) with Heavy (2.5x) rain spillover around it.",
                traffic_level=TrafficLevel.HEAVY,
                closure_count=16,
                affected_roads=["Central Dhanmondi Waterlogged Pocket (Blocked)", "Surrounding Bypass Grid (2.5x)"]
            )
        ]

    def apply_preset(self, preset_id: str) -> Dict[str, Any]:
        """
        Deterministically configures the road network according to one of the 8 approved scenarios.
        """
        self._ensure_graph_ready()

        # Step 1: Clean reset to baseline
        for edge_id in list(self.modified_edges.keys()):
            edge = self.engine.edges_dict.get(edge_id)
            if edge:
                base_speed = float(edge.get("base_speed_kph", 20.0))
                edge["traffic_multiplier"] = 1.0
                edge["traffic_level"] = TrafficLevel.FREE_FLOW.value
                edge["is_blocked"] = False
                edge["effective_speed_kph"] = base_speed
        self.modified_edges.clear()

        # Step 2: Apply preset actions
        if preset_id == "preset_normal":
            desc = "Applied Preset 1: Normal Traffic (Baseline Free Flow, 0 Closures)"

        elif preset_id == "preset_moderate":
            target_edges = self._find_edges_by_road_names(["মিরপুর", "সাতমসজিদ", "mirpur", "satmasjid", "trunk", "secondary"])
            mult = self.multipliers_config[TrafficLevel.MODERATE]
            for eid in target_edges:
                edge = self.engine.edges_dict[eid]
                base_speed = float(edge.get("base_speed_kph", 20.0))
                edge["traffic_multiplier"] = mult
                edge["traffic_level"] = TrafficLevel.MODERATE.value
                edge["effective_speed_kph"] = round(base_speed / mult, 2)
                self.modified_edges[eid] = {
                    "edge_id": eid, "u": edge["u"], "v": edge["v"],
                    "name": edge.get("name", "Unnamed"), "road_type": edge.get("road_type", "secondary"),
                    "traffic_level": TrafficLevel.MODERATE.value, "traffic_multiplier": mult,
                    "is_blocked": False, "base_speed_kph": base_speed,
                    "effective_speed_kph": round(base_speed / mult, 2), "length": float(edge.get("length", 0.0))
                }
            desc = f"Applied Preset 2: Moderate Congestion (1.5x) to {len(target_edges)} arterial edges"

        elif preset_id == "preset_heavy":
            target_edges = self._find_edges_by_road_names(["মিরপুর", "সাতমসজিদ", "27", "ধানমণ্ডি ২", "mirpur", "satmasjid", "trunk", "secondary", "tertiary"])
            mult = self.multipliers_config[TrafficLevel.HEAVY]
            for eid in target_edges:
                edge = self.engine.edges_dict[eid]
                base_speed = float(edge.get("base_speed_kph", 20.0))
                edge["traffic_multiplier"] = mult
                edge["traffic_level"] = TrafficLevel.HEAVY.value
                edge["effective_speed_kph"] = round(base_speed / mult, 2)
                self.modified_edges[eid] = {
                    "edge_id": eid, "u": edge["u"], "v": edge["v"],
                    "name": edge.get("name", "Unnamed"), "road_type": edge.get("road_type", "secondary"),
                    "traffic_level": TrafficLevel.HEAVY.value, "traffic_multiplier": mult,
                    "is_blocked": False, "base_speed_kph": base_speed,
                    "effective_speed_kph": round(base_speed / mult, 2), "length": float(edge.get("length", 0.0))
                }
            desc = f"Applied Preset 3: Heavy Congestion (2.5x) to {len(target_edges)} arterial and collector edges"

        elif preset_id == "preset_severe":
            bbox = BoundingBox(min_lat=23.738, min_lon=90.368, max_lat=23.755, max_lon=90.383)
            target_edges = self._find_edges_in_bbox(bbox)
            mult = self.multipliers_config[TrafficLevel.SEVERE]
            for eid in target_edges:
                edge = self.engine.edges_dict[eid]
                base_speed = float(edge.get("base_speed_kph", 20.0))
                edge["traffic_multiplier"] = mult
                edge["traffic_level"] = TrafficLevel.SEVERE.value
                edge["effective_speed_kph"] = round(base_speed / mult, 2)
                self.modified_edges[eid] = {
                    "edge_id": eid, "u": edge["u"], "v": edge["v"],
                    "name": edge.get("name", "Unnamed"), "road_type": edge.get("road_type", "residential"),
                    "traffic_level": TrafficLevel.SEVERE.value, "traffic_multiplier": mult,
                    "is_blocked": False, "base_speed_kph": base_speed,
                    "effective_speed_kph": round(base_speed / mult, 2), "length": float(edge.get("length", 0.0))
                }
            desc = f"Applied Preset 4: Severe Congestion (4.0x) to {len(target_edges)} core Dhanmondi edges"

        elif preset_id == "preset_single_closure":
            # 1 critical arterial link on Mirpur road
            closure_edge = "123044374_3739507097_0"
            if closure_edge not in self.engine.edges_dict:
                trunk_candidates = [e["id"] for e in self.engine.edges_dict.values() if e.get("road_type") == "trunk"]
                closure_edge = trunk_candidates[0] if trunk_candidates else list(self.engine.edges_dict.keys())[0]

            edge = self.engine.edges_dict[closure_edge]
            edge["is_blocked"] = True
            base_speed = float(edge.get("base_speed_kph", 20.0))
            self.modified_edges[closure_edge] = {
                "edge_id": closure_edge, "u": edge["u"], "v": edge["v"],
                "name": edge.get("name", "Unnamed"), "road_type": edge.get("road_type", "trunk"),
                "traffic_level": TrafficLevel.FREE_FLOW.value, "traffic_multiplier": 1.0,
                "is_blocked": True, "base_speed_kph": base_speed,
                "effective_speed_kph": base_speed, "length": float(edge.get("length", 0.0))
            }
            desc = f"Applied Preset 5: Single Road Closure on arterial segment '{closure_edge}'"

        elif preset_id == "preset_multi_closure":
            # 3 key arterial segments
            closure_candidates = ["123044374_3739507097_0", "154346107_6251877241_0", "265577892_1806252828_0"]
            valid_targets = [eid for eid in closure_candidates if eid in self.engine.edges_dict]
            if len(valid_targets) < 3:
                more = [e["id"] for e in self.engine.edges_dict.values() if e.get("road_type") in ("trunk", "secondary") and e["id"] not in valid_targets]
                valid_targets.extend(more[:3 - len(valid_targets)])

            for eid in valid_targets:
                edge = self.engine.edges_dict[eid]
                edge["is_blocked"] = True
                base_speed = float(edge.get("base_speed_kph", 20.0))
                self.modified_edges[eid] = {
                    "edge_id": eid, "u": edge["u"], "v": edge["v"],
                    "name": edge.get("name", "Unnamed"), "road_type": edge.get("road_type", "secondary"),
                    "traffic_level": TrafficLevel.FREE_FLOW.value, "traffic_multiplier": 1.0,
                    "is_blocked": True, "base_speed_kph": base_speed,
                    "effective_speed_kph": base_speed, "length": float(edge.get("length", 0.0))
                }
            desc = f"Applied Preset 6: Multiple Closures (3 arterial segments blocked)"

        elif preset_id == "preset_combined":
            # Block 2 arterial edges + Heavy (2.5x) on remaining arterials
            closure_candidates = ["123044374_3739507097_0", "154346107_6251877241_0"]
            valid_closures = [eid for eid in closure_candidates if eid in self.engine.edges_dict]
            for eid in valid_closures:
                edge = self.engine.edges_dict[eid]
                edge["is_blocked"] = True
                base_speed = float(edge.get("base_speed_kph", 20.0))
                self.modified_edges[eid] = {
                    "edge_id": eid, "u": edge["u"], "v": edge["v"],
                    "name": edge.get("name", "Unnamed"), "road_type": edge.get("road_type", "trunk"),
                    "traffic_level": TrafficLevel.FREE_FLOW.value, "traffic_multiplier": 1.0,
                    "is_blocked": True, "base_speed_kph": base_speed,
                    "effective_speed_kph": base_speed, "length": float(edge.get("length", 0.0))
                }

            # Congest other arterials
            other_arterials = [eid for eid in self._find_edges_by_road_names(["satmasjid", "সাতমসজিদ", "secondary"]) if eid not in valid_closures]
            mult = self.multipliers_config[TrafficLevel.HEAVY]
            for eid in other_arterials:
                edge = self.engine.edges_dict[eid]
                base_speed = float(edge.get("base_speed_kph", 20.0))
                edge["traffic_multiplier"] = mult
                edge["traffic_level"] = TrafficLevel.HEAVY.value
                edge["effective_speed_kph"] = round(base_speed / mult, 2)
                self.modified_edges[eid] = {
                    "edge_id": eid, "u": edge["u"], "v": edge["v"],
                    "name": edge.get("name", "Unnamed"), "road_type": edge.get("road_type", "secondary"),
                    "traffic_level": TrafficLevel.HEAVY.value, "traffic_multiplier": mult,
                    "is_blocked": False, "base_speed_kph": base_speed,
                    "effective_speed_kph": round(base_speed / mult, 2), "length": float(edge.get("length", 0.0))
                }
            desc = f"Applied Preset 7: Combined Closures ({len(valid_closures)}) + Heavy Congestion on {len(other_arterials)} bypass edges"

        elif preset_id == "preset_disconnection":
            # Test source node 12633560757: block ALL outgoing edges
            src_node = 12633560757
            outgoing = self.engine.get_outgoing_edges(src_node)
            blocked_count = 0
            for edge in outgoing:
                eid = edge["id"]
                edge["is_blocked"] = True
                base_speed = float(edge.get("base_speed_kph", 20.0))
                self.modified_edges[eid] = {
                    "edge_id": eid, "u": edge["u"], "v": edge["v"],
                    "name": edge.get("name", "Unnamed"), "road_type": edge.get("road_type", "residential"),
                    "traffic_level": TrafficLevel.FREE_FLOW.value, "traffic_multiplier": 1.0,
                    "is_blocked": True, "base_speed_kph": base_speed,
                    "effective_speed_kph": base_speed, "length": float(edge.get("length", 0.0))
                }
                blocked_count += 1
            desc = f"Applied Preset 8: No-Route Disconnection (all {blocked_count} outgoing edges from node {src_node} blocked)"

        elif preset_id == "preset_waterlogging":
            blocked_count, slowed_count = self._apply_waterlogging_zones(
                center_lat=23.7460,
                center_lon=90.3755,
                core_radius_meters=120.0,
                buffer_radius_meters=300.0,
                buffer_traffic_level=TrafficLevel.HEAVY
            )
            desc = (
                f"Applied Preset 9: Heavy Rain & Waterlogging "
                f"({blocked_count} submerged edges blocked, {slowed_count} nearby edges slowed to 2.5x)"
            )

        else:
            return {
                "success": False,
                "message": f"Unknown preset ID '{preset_id}'.",
                "current_state": self.get_current_state()
            }

        self.version += 1
        self.active_preset = preset_id
        self._record_revision(desc)

        return {
            "success": True,
            "message": desc,
            "preset_id": preset_id,
            "current_state": self.get_current_state()
        }

# Global singleton instance
scenario_manager = ScenarioManager.get_instance()

 