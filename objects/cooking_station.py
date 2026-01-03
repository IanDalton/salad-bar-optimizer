import simpy
import logging


logger = logging.getLogger(__name__)


class CookingStation:
    def __init__(self, env, name, kind="HOT", location="ISLAND", capacity=2, load_time=5):
        self.env = env
        self.name = name
        self.kind = kind
        self.location = location
        self.capacity = capacity  # e.g., Fryer has 2 baskets
        self.load_time = load_time

        # Track what's cooking: [ {id: 1, status: 'cooking'}, ... ]
        self.slots = []

        # A resource to limit how many baskets we have
        self.resource = simpy.Resource(env, capacity=capacity)

    def add_item(self, item_name, cook_time_seconds, wait_for_completion=False):
        """Chef calls this to drop food. Chef is blocked only for the load step."""

        # 1. Check if there is space
        if len(self.slots) >= self.capacity:
            logger.debug("[%0.1fs] %s is FULL; waiting", self.env.now, self.name)

        with self.resource.request() as req:
            yield req  # Wait for a basket

            # 2. Loading Time (Chef is busy here)
            yield self.env.timeout(self.load_time)
            logger.info("[%0.1fs] Chef loaded %s into %s", self.env.now, item_name, self.name)

            # 3. START BACKGROUND COOKING
            cook_proc = self.env.process(self._cook_process(item_name, cook_time_seconds))
            if wait_for_completion:
                yield cook_proc

    def _cook_process(self, item_name, duration):
        """Internal process: The machine doing the work."""
        slot_info = {"item": item_name, "status": "COOKING"}
        self.slots.append(slot_info)

        yield self.env.timeout(duration)

        slot_info["status"] = "DONE"
        logger.info("[%0.1fs] %s is ready in %s", self.env.now, item_name, self.name)
        self.slots.remove(slot_info)
