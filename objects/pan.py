import simpy


class KitchenPan:
    def __init__(self, env, name, dims_str, section, max_portions=20):
        self.env = env
        self.name = name
        
        # 1. PARSE DIMENSIONS (e.g., "325 x 265" -> 325, 265)
        # Useful for your layout visualization later
        w, h = map(int, dims_str.split(' x '))
        self.width = w
        self.height = h
        
        self.section = section
        
        # 2. THE SIMPY OBJECT (The "Fuel Tank")
        # Capacity: How many scoops until empty?
        # Init: Starts full
        self.container = simpy.Container(env, capacity=max_portions, init=max_portions)
        
    def take_scoop(self, amount):
        if self.container.level < amount:
            print(f"      \U000026A0\uFE0F {self.name} IS EMPTY! Waiting for refill...")
        yield self.container.get(amount)


    