import simpy
import random
import logging
from pydantic import BaseModel
from enum import Enum
from objects.pan import KitchenPan


logger = logging.getLogger(__name__)
class ChefConfig(BaseModel):
    speed: float  # Multiplier for how fast the chef works
    skills: list[str]  # List of sections or stations the chef can handle

class ChefRole(Enum):
    HEAD_CHEF = ChefConfig(speed=0.7, skills=["ALL"])  # Fast and can do everything
    LINE_COOK = ChefConfig(speed=1.0, skills=["COLD_RAIL", "FRYER"])  # Standard speed, limited skills

    @property
    def config(self) -> ChefConfig:
        return self.value

    @property
    def speed(self) -> float:
        return self.value.speed

    @property
    def skills(self) -> list[str]:
        return self.value.skills

# --- 1. THE CHEF OBJECT ---
class Chef:
    chefs: dict[str, "Chef"] = {}
    def __init__(self, env, name, role: ChefRole):
        self.env = env
        self.name = name
        self.role = role
        self.kitchen_pans = KitchenPan.pans
        self.location = "COLD_RAIL"
        
        # SimPy Resource: The chef themselves is a resource (capacity=1)
        # This allows the Order Dispatcher to "grab" a chef when they are free.
        self.resource = simpy.Resource(env, capacity=1)
        if name in Chef.chefs:
            raise ValueError(f"Chef with name {name} already exists!")
        Chef.chefs[name] = self

    def can_make(self, order_ingredients):
        """Check if this chef is qualified to make the order"""
        if "ALL" in self.role.skills:
            return True
            
        # Check if every ingredient is in the chef's allowed sections
        for ingredient_name in order_ingredients:
            # Find which section this ingredient belongs to
            # (In a real app, you'd lookup the ingredient object)
            pan:KitchenPan = self.kitchen_pans.get(ingredient_name)
            if pan and pan.pan_config.condiment not in self.role.skills:
                return False
        return True

    def can_run_skill(self, skill: str) -> bool:
        if "ALL" in self.role.skills:
            return True
        return skill in self.role.skills

    def walk_to(self, path_manager, destination: str):
        if not path_manager:
            return
        if self.location == destination:
            return
        yield from path_manager.move(self.name, self.location, destination, self.role.speed)
        self.location = destination

    def make_order(self, order_id, ingredients, path_manager=None):
        """The process of physically making the salad"""
        logger.info("[%0.1fs] %s (%s) STARTED Order #%s", self.env.now, self.name, self.role.name, order_id)
        if path_manager:
            yield from self.walk_to(path_manager, "COLD_RAIL")
        for item_name in ingredients:
            pan = self.kitchen_pans.get(item_name)
            if not pan: continue

            # 1. Walk & Scoop Time (Adjusted by Chef Speed)
            base_time = 2.0  # Standard time to scoop
            actual_time = base_time * self.role.speed
            
            yield self.env.timeout(actual_time)
            
            # 2. Update Inventory (Consume 1 portion)
            # If empty, this will BLOCK here until refilled
            yield self.env.process(pan.take_scoop(1))
            
        logger.info("[%0.1fs] %s FINISHED Order #%s", self.env.now, self.name, order_id)

    def run_station_job(self, order_id, station, item_name, cook_time_seconds, path_manager, wait_for_completion=True):
        logger.info("[%0.1fs] %s heading to %s for Order #%s (%s)", self.env.now, self.name, station.name, order_id, item_name)
        yield from self.walk_to(path_manager, station.location)
        yield self.env.process(station.add_item(item_name, cook_time_seconds, wait_for_completion=wait_for_completion))
        yield from self.walk_to(path_manager, "PASS")
        logger.info("[%0.1fs] %s from %s delivered to PASS for Order #%s", self.env.now, item_name, station.name, order_id)
