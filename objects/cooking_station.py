import simpy

class CookingStation:
    def __init__(self, env, name, capacity=2):
        self.env = env
        self.name = name
        self.capacity = capacity  # e.g., Fryer has 2 baskets
        
        # Track what's cooking: [ {id: 1, status: 'cooking'}, ... ]
        self.slots = [] 
        
        # A resource to limit how many baskets we have
        self.resource = simpy.Resource(env, capacity=capacity)

    def add_item(self, item_name, cook_time_seconds):
        """Chef calls this to drop food. Chef is blocked ONLY for loading time."""
        
        # 1. Check if there is space
        if len(self.slots) >= self.capacity:
            print(f"[{self.env.now}] {self.name} is FULL! Chef must wait.")
        
        with self.resource.request() as req:
            yield req # Wait for a basket
            
            # 2. Loading Time (Chef is busy here)
            yield self.env.timeout(5) 
            print(f"[{self.env.now}] \U0001F373 Chef loaded {item_name} into {self.name}. Walking away...")
            
            # 3. START BACKGROUND COOKING (Chef is NOT blocked by this)
            self.env.process(self._cook_process(item_name, cook_time_seconds))

    def _cook_process(self, item_name, duration):
        """Internal process: The machine doing the work"""
        slot_info = {"item": item_name, "status": "COOKING"}
        self.slots.append(slot_info)
        
        # The Machine Waits, NOT the Chef
        yield self.env.timeout(duration)
        
        slot_info["status"] = "DONE"
        print(f"[{self.env.now}] \U0001F514 DING! {item_name} is ready in {self.name}!")
        
        # (Optional) logic here for food burning if not picked up