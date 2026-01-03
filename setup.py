from objects.pan import KitchenPan,PanSection,PanConfig
from objects.chef import Chef, ChefConfig, ChefRole
from objects.cooking_station import CookingStation
from objects.layout import KitchenPathManager
from objects.condiment import Condiment
import simpy
import random
import logging


logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


class SimulationStats:
  def __init__(self):
    self.order_counts = {"created": 0, "completed": 0}
    self.order_types = {}
    self.station_counts = {}
    self.order_starts = {}  # order_id -> (type, start_time)
    self.durations = []

  def record_order_created(self, order_id, order_type, start_time):
    self.order_counts["created"] += 1
    self.order_types[order_type] = self.order_types.get(order_type, 0) + 1
    self.order_starts[order_id] = (order_type, start_time)

  def record_order_completed(self, order_id, order_type, end_time):
    self.order_counts["completed"] += 1
    if order_id in self.order_starts:
      _, start_time = self.order_starts.pop(order_id)
      self.durations.append(end_time - start_time)

  def record_station_use(self, station_key):
    self.station_counts[station_key] = self.station_counts.get(station_key, 0) + 1

  def print_summary(self):
    logger.info("=== SHIFT SUMMARY ===")
    logger.info("Orders created:   %s", self.order_counts['created'])
    logger.info("Orders completed: %s", self.order_counts['completed'])
    for order_type, count in sorted(self.order_types.items()):
      logger.info("  %s: %s", order_type, count)

    if self.durations:
      avg = sum(self.durations) / len(self.durations)
      fastest = min(self.durations)
      slowest = max(self.durations)
      logger.info("Avg ticket time: %0.1fs (fastest %0.1fs, slowest %0.1fs)", avg, fastest, slowest)
    else:
      logger.info("Avg ticket time: n/a")

    if self.station_counts:
      logger.info("Station touches:")
      for key, count in sorted(self.station_counts.items()):
        logger.info("  %s: %s", key, count)
# --- 3. THE DISPATCHER (The Brain) ---

def wait_for_skill(env, chefs, skill: str, order_id: int):
  while True:
    available = [c for c in chefs if c.resource.count < c.resource.capacity and c.can_run_skill(skill)]
    if available:
      random.shuffle(available)
      return available[0]
    logger.debug("[%0.1fs] PENDING Order #%s waiting for %s chef", env.now, order_id, skill)
    yield env.timeout(1)


def run_salad_job(env, chef, order_id, ingredients, path_manager):
  with chef.resource.request() as req:
    yield req
    yield env.process(chef.make_order(order_id, ingredients, path_manager))


def run_hot_job(env, chef, order_id, station, item_name, cook_time_seconds, path_manager):
  with chef.resource.request() as req:
    yield req
    yield env.process(chef.run_station_job(order_id, station, item_name, cook_time_seconds, path_manager))


def assign_salad(env, chefs, order_id, ingredients, kitchen_pans, path_manager, stats):
  chef = yield env.process(wait_for_skill(env, chefs, "COLD_RAIL", order_id))
  stats.record_station_use("COLD_RAIL")
  yield env.process(run_salad_job(env, chef, order_id, ingredients, path_manager))


def assign_hot(env, chefs, order_id, station_key, item_name, cook_time_seconds, path_manager, hot_line, stats):
  chef = yield env.process(wait_for_skill(env, chefs, station_key, order_id))
  station = hot_line[station_key]
  stats.record_station_use(station_key)
  yield env.process(run_hot_job(env, chef, order_id, station, item_name, cook_time_seconds, path_manager))


def dispatch_order(env, order_id, order, chefs, kitchen_pans, path_manager, hot_line, stats):
  stats.record_order_created(order_id, order["type"], env.now)
  logger.info("[%0.1fs] NEW TICKET #%s: %s", env.now, order_id, order['label'])
  tasks = []
  if order.get("salad"):
    tasks.append(env.process(assign_salad(env, chefs, order_id, order["salad"], kitchen_pans, path_manager, stats)))
  for hot in order.get("hot_items", []):
    tasks.append(env.process(assign_hot(env, chefs, order_id, hot["station"], hot["item"], hot["cook_time"], path_manager, hot_line, stats)))

  if tasks:
    yield simpy.events.AllOf(env, tasks)
  stats.record_order_completed(order_id, order["type"], env.now)
  logger.info("[%0.1fs] Order #%s plated at the PASS", env.now, order_id)


def order_generator(env, chefs, kitchen_pans, path_manager, hot_line, stats):
  order_id = 0
  while True:
    yield env.timeout(random.uniform(5, 10))
    order_id += 1

    order_type = random.choices(
      ["SALAD", "BURGER_COMBO", "SALAD_AND_FRIES"],
      weights=[0.35, 0.35, 0.30],
      k=1,
    )[0]

    if order_type == "BURGER_COMBO":
      order = {
        "label": "Cheeseburger + Fries",
        "type": "BURGER_COMBO",
        "hot_items": [
          {"station": "GRILL", "item": "Cheeseburger", "cook_time": 8},
          {"station": "FRYER", "item": "Fries", "cook_time": 5},
        ],
      }
    elif order_type == "SALAD_AND_FRIES":
      order = {
        "label": "Salad + Fries",
        "type": "SALAD_AND_FRIES",
        "salad": ["Mixed Greens", "Tomatoes", "Corn"],
        "hot_items": [
          {"station": "FRYER", "item": "Fries", "cook_time": 5},
        ],
      }
    else:
      order = {
        "label": "Salad Bowl",
        "type": "SALAD",
        "salad": ["Mixed Greens", "Tomatoes", "Corn"],
      }

    env.process(dispatch_order(env, order_id, order, chefs, kitchen_pans, path_manager, hot_line, stats))


# --- 4. RUN SIMULATION ---
env = simpy.Environment()
path_manager = KitchenPathManager(env)
stats = SimulationStats()

# Set up pans
KitchenPan(env, PanConfig(condiment=Condiment.MIXED_GREENS, dimensions=PanSection.HALF))
KitchenPan(env, PanConfig(condiment=Condiment.SHREDDED_LETTUCE, dimensions=PanSection.HALF))
KitchenPan(env, PanConfig(condiment=Condiment.TOMATOES, dimensions=PanSection.SIXTH))
KitchenPan(env, PanConfig(condiment=Condiment.CORN, dimensions=PanSection.NINTH))
KitchenPan(env, PanConfig(condiment=Condiment.DICED_CHICKEN, dimensions=PanSection.SIXTH))
pans = KitchenPan.pans

# Hot line stations mapped to the middle “island”
hot_line = {
  "GRILL": CookingStation(env, "Grill", kind="GRILL", location="GRILL", capacity=10, load_time=4),
  "FRYER": CookingStation(env, "Fryer", kind="FRYER", location="FRYER", capacity=2, load_time=3),
  "FRYER2": CookingStation(env, "Fryer", kind="FRYER", location="FRYER", capacity=2, load_time=3),
}

# Setup Staff
Chef(env, "Alice", ChefRole.HEAD_CHEF)
Chef(env, "Bob", ChefRole.LINE_COOK)
staff = list(Chef.chefs.values())

# Start Generator
env.process(order_generator(env, staff, pans, path_manager, hot_line, stats))

# Run
env.run(until=6000)
stats.print_summary()