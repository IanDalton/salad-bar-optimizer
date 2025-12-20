import simpy
import random

# --- CONFIGURATION ---
ROLES = {
    "Head Chef": {
        "speed": 0.7,   # Takes 70% of standard time (Fast)
        "skills": ["ALL"]
    },
    "Line Cook": {
        "speed": 1.0,   # Standard time
        "skills": ["Salad and Cold Toppings"]
    }
}

# --- 1. THE CHEF OBJECT ---
class Chef:
    def __init__(self, env, name, role_name, kitchen_pans):
        self.env = env
        self.name = name
        self.role_name = role_name
        self.props = ROLES[role_name]
        self.kitchen_pans = kitchen_pans
        
        # SimPy Resource: The chef themselves is a resource (capacity=1)
        # This allows the Order Dispatcher to "grab" a chef when they are free.
        self.resource = simpy.Resource(env, capacity=1)

    def can_make(self, order_ingredients):
        """Check if this chef is qualified to make the order"""
        if "ALL" in self.props['skills']:
            return True
            
        # Check if every ingredient is in the chef's allowed sections
        for ingredient_name in order_ingredients:
            # Find which section this ingredient belongs to
            # (In a real app, you'd lookup the ingredient object)
            pan = self.kitchen_pans.get(ingredient_name)
            if pan and pan.section not in self.props['skills']:
                return False
        return True

    def make_order(self, order_id, ingredients):
        """The process of physically making the salad"""
        print(f"[{self.env.now:5.1f}s] \U0001F468\u200D\U0001F373 {self.name} ({self.role_name}) STARTED Order #{order_id}")
        
        for item_name in ingredients:
            pan = self.kitchen_pans.get(item_name)
            if not pan: continue

            # 1. Walk & Scoop Time (Adjusted by Chef Speed)
            base_time = 2.0  # Standard time to scoop
            actual_time = base_time * self.props['speed']
            
            yield self.env.timeout(actual_time)
            
            # 2. Update Inventory (Consume 1 portion)
            # If empty, this will BLOCK here until refilled
            yield self.env.process(pan.take_scoop(1))
            
        print(f"[{self.env.now:5.1f}s] \U00002705 {self.name} FINISHED Order #{order_id}")
