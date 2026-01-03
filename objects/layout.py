import simpy
from dataclasses import dataclass
import logging


logger = logging.getLogger(__name__)



@dataclass
class PathSegment:
    name: str
    length: float  # meters (relative units)
    capacity: int = 1

    def build_resource(self, env):
        return simpy.Resource(env, capacity=self.capacity)


class KitchenPathManager:
    """Simple corridor model to let chefs block each other while walking."""

    def __init__(self, env, base_walk_speed=1.4):
        self.env = env
        self.base_walk_speed = base_walk_speed  # meters per second baseline

        # Segments reflect the physical layout described by the user
        self.segments = {
            "prep_corridor": {
                "segment": PathSegment("prep_corridor", length=8.0, capacity=1),
                "resource": None,
            },
            "island_lane": {
                "segment": PathSegment("island_lane", length=12.0, capacity=1),
                "resource": None,
            },
            "pass_lane": {
                "segment": PathSegment("pass_lane", length=10.0, capacity=1),
                "resource": None,
            },
            "direct": {
                "segment": PathSegment("direct", length=6.0, capacity=2),
                "resource": None,
            },
        }

        for entry in self.segments.values():
            entry["resource"] = entry["segment"].build_resource(env)

        # Map start/end to a sequence of segments. Keys are tuples of location labels.
        self.routes = {
            ("COLD_RAIL", "GRILL"): ["prep_corridor", "island_lane"],
            ("COLD_RAIL", "FRYER"): ["prep_corridor", "island_lane"],
            ("COLD_RAIL", "PASS"): ["prep_corridor", "pass_lane"],
            ("GRILL", "PASS"): ["pass_lane"],
            ("FRYER", "PASS"): ["island_lane", "pass_lane"],
        }

    def move(self, chef_name: str, start: str, end: str, speed_multiplier: float):
        route_key = (start, end)
        reverse_key = (end, start)
        segments = self.routes.get(route_key) or self.routes.get(reverse_key)
        if not segments:
            segments = ["direct"]

        for seg_name in segments:
            entry = self.segments[seg_name]
            segment = entry["segment"]
            resource = entry["resource"]
            with resource.request() as req:
                yield req
                walk_seconds = (segment.length / self.base_walk_speed) * speed_multiplier
                logger.debug("[%0.1fs] WALK %s entering %s (%s -> %s)", self.env.now, chef_name, seg_name, start, end)
                yield self.env.timeout(walk_seconds)
                logger.debug("[%0.1fs] WALK %s cleared %s", self.env.now, chef_name, seg_name)