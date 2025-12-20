import simpy
from pydantic import BaseModel
from enum import Enum
from objects.condiment import Condiment

class PanConfig(BaseModel):
    condiment: Condiment
    dimensions: PanSection
    max_portions: int = 20

class PanSection(tuple, Enum):
    NINTH = (176, 108)  # GN 1/9 
    SIXTH = (176, 162)  # GN 1/6 
    HALF  = (325, 265)  # GN 1/2 
    
    @property
    def x(self):
        return self.value[0]
    @property
    def y(self):
        return self.value[1]
    def __str__(self):
        return f"{self.value[0]} x {self.value[1]}"

class KitchenPan:
    pans = {}
    def __init__(self, env, pan_config: PanConfig):
        self.env = env
        self.name = pan_config.condiment
        self.pan_config = pan_config
        self.container = simpy.Container(env, capacity=pan_config.max_portions, init=pan_config.max_portions)
        if self.name in KitchenPan.pans:
            raise ValueError(f"Pan with name {self.name} already exists!")
        KitchenPan.pans[self.name] = self
        
    def take_scoop(self, amount):
        if self.container.level < amount:
            print(f"      \U000026A0\uFE0F {self.name} IS EMPTY! Waiting for refill...")
        yield self.container.get(amount)


    