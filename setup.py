from objects.pan import KitchenPan
from objects.chef import Chef
import simpy
import random
# Your Menu Data
sections = [
  {
    "section": "Salad and Cold Toppings",
    "items": [
      { "name": "Mixed Greens", "dimensions_mm": "325 x 265" },
      { "name": "Shredded Lettuce", "dimensions_mm": "325 x 265" },
      { "name": "Tomatoes", "dimensions_mm": "176 x 162" },
      { "name": "Corn", "dimensions_mm": "176 x 108" },
      # ... (Add the rest of your list here)
    ]
  }
]# --- 3. THE DISPATCHER (The Brain) ---
def order_generator(env, chefs, kitchen_pans):
    order_id = 0
    while True:
        # Orders arrive every 5-10 seconds
        yield env.timeout(random.uniform(5, 10))
        order_id += 1
        
        # Generate a Random Order
        # 50% chance of complex order (needs Protein), 50% simple (Veggie only)
        is_complex = random.choice([True, False])
        
        if is_complex:
            ingredients = ["Mixed Greens", "Tomatoes", "Diced Chicken"] # Chicken = Protein
            type_str = "COMPLEX (Needs Protein)"
        else:
            ingredients = ["Mixed Greens", "Tomatoes", "Corn"] # All Veggie
            type_str = "SIMPLE (Veggie)"

        print(f"[{env.now:5.1f}s] \U0001F4C4 NEW TICKET #{order_id}: {type_str}")

        # --- DISPATCH LOGIC ---
        # Try to find a free chef who is QUALIFIED
        assigned = False
        
        # Shuffle chefs to randomize who gets picked if both are free
        available_chefs = list(chefs)
        random.shuffle(available_chefs)

        for chef in available_chefs:
            # Check 1: Is chef busy? (If count < capacity, they are free)
            if chef.resource.count < chef.resource.capacity:
                # Check 2: Are they qualified?
                if chef.can_make(ingredients):
                    # Assign the job!
                    # We start a separate process for the chef to work
                    env.process(run_chef_job(env, chef, order_id, ingredients))
                    assigned = True
                    break
        
        if not assigned:
            print(f"      \U000023F3 Order #{order_id} is QUEUED (No qualified chef free)")

def run_chef_job(env, chef, order_id, ingredients):
    """Wrapper to request the chef resource and do the work"""
    with chef.resource.request() as req:
        yield req # Wait for chef (instant if we checked correctly, but safe)
        yield env.process(chef.make_order(order_id, ingredients))


# --- 4. RUN SIMULATION ---
env = simpy.Environment()

# Setup Inventory
pans = {
    "Mixed Greens": KitchenPan(env, name="Mixed Greens", dims_str="325 x 265", section="Salad and Cold Toppings"),
    "Tomatoes": KitchenPan(env, name="Tomatoes", dims_str="176 x 162", section="Salad and Cold Toppings"),
    "Corn": KitchenPan(env, name="Corn", dims_str="176 x 108", section="Salad and Cold Toppings"),
    "Diced Chicken": KitchenPan(env, name="Diced Chicken", dims_str="200 x 150", section="Proteins and Sides"),
}

# Setup Staff
staff = [
    Chef(env, "Gordon", "Head Chef", pans), # Can do everything, fast
    Chef(env, "Remy", "Line Cook", pans),   # Can only do Veggie, normal speed
]

# Start Generator
env.process(order_generator(env, staff, pans))

# Run
env.run(until=60)