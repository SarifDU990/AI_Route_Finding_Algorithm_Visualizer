from enum import Enum
from dataclasses import dataclass
from typing import Optional, List

class EventType(str, Enum):
    START = "START"
    NODE_DISCOVERED = "NODE_DISCOVERED"
    NODE_EXPANDED = "NODE_EXPANDED"
    EDGE_RELAXED = "EDGE_RELAXED"
    NODE_REVISITED = "NODE_REVISITED"
    GOAL_FOUND = "GOAL_FOUND"
    SEARCH_FAILED = "SEARCH_FAILED"
    DEPTH_ITERATION_START = "DEPTH_ITERATION_START" # Specific to IDS

@dataclass
class SearchEvent:
    """
    Deterministic step representation of algorithm execution for synchronized visualization.
    """
    step: int
    event_type: EventType
    node_id: int
    neighbor_id: Optional[int] = None
    edge_id: Optional[str] = None
    g_cost: Optional[float] = None
    f_cost: Optional[float] = None
    depth: Optional[int] = None
    frontier_size: int = 0

class EventTracer:
    """
    Collects execution trace events up to a configurable maximum to prevent unbounded
    memory consumption on massive searches while accurately recording step sequences.
    """
    def __init__(self, max_events: int = 10000):
        self.max_events = max_events
        self.events: List[SearchEvent] = []
        self.step_counter = 0

    def add_event(
        self,
        event_type: EventType,
        node_id: int,
        neighbor_id: Optional[int] = None,
        edge_id: Optional[str] = None,
        g_cost: Optional[float] = None,
        f_cost: Optional[float] = None,
        depth: Optional[int] = None,
        frontier_size: int = 0
    ):
        event = SearchEvent(
            step=self.step_counter,
            event_type=event_type,
            node_id=node_id,
            neighbor_id=neighbor_id,
            edge_id=edge_id,
            g_cost=round(g_cost, 4) if g_cost is not None else None,
            f_cost=round(f_cost, 4) if f_cost is not None else None,
            depth=depth,
            frontier_size=frontier_size
        )
        self.step_counter += 1

        if len(self.events) < self.max_events:
            self.events.append(event)
        elif event_type in [EventType.GOAL_FOUND, EventType.SEARCH_FAILED]:
            # Always ensure terminal events are preserved
            if len(self.events) == self.max_events:
                self.events.pop()
            self.events.append(event)

    def get_events(self) -> List[SearchEvent]:
        return self.events

