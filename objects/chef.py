import simpy
import random
from pydantic import BaseModel
from enum import Enum
from objects.pan import KitchenPan
class ChefConfig(BaseModel):
    speed: float  # Multiplier for how fast the chef works
    skills: list[str]  # List of sections the chef can handle

class ChefRole(Enum):
    HEAD_CHEF = ChefConfig(speed=0.7, skills=["ALL"])  # Fast and can do everything
    LINE_COOK = ChefConfig(speed=1.0, skills=["Salad and Cold Toppings"])  # Standard speed, limited skills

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

    def make_order(self, order_id, ingredients):
        """The process of physically making the salad"""
        print(f"[{self.env.now:5.1f}s] \U0001F468\u200D\U0001F373 {self.name} ({self.role.name}) STARTED Order #{order_id}")
        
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
            
        print(f"[{self.env.now:5.1f}s] \U00002705 {self.name} FINISHED Order #{order_id}")
