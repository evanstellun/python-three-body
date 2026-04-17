import numpy as np
from dataclasses import dataclass, field
from typing import List, Optional, Tuple
import random


@dataclass
class Vector3:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    
    def __add__(self, other):
        return Vector3(self.x + other.x, self.y + other.y, self.z + other.z)
    
    def __sub__(self, other):
        return Vector3(self.x - other.x, self.y - other.y, self.z - other.z)
    
    def __mul__(self, scalar):
        return Vector3(self.x * scalar, self.y * scalar, self.z * scalar)
    
    def __truediv__(self, scalar):
        return Vector3(self.x / scalar, self.y / scalar, self.z / scalar)
    
    def magnitude(self):
        return np.sqrt(self.x ** 2 + self.y ** 2 + self.z ** 2)
    
    def normalize(self):
        mag = self.magnitude()
        if mag == 0:
            return Vector3(0, 0, 0)
        return self / mag
    
    def to_tuple(self):
        return (self.x, self.y, self.z)
    
    def to_array(self):
        return np.array([self.x, self.y, self.z])


@dataclass
class CelestialBody:
    name: str
    mass: float
    position: Vector3
    velocity: Vector3
    radius: float
    color: Tuple[float, float, float]
    is_star: bool = False
    is_fragment: bool = False
    trail: List[Vector3] = field(default_factory=list)
    
    def __post_init__(self):
        self.trail = [Vector3(self.position.x, self.position.y, self.position.z)]


class PhysicsEngine:
    G = 1.0
    SOFTENING = 0.1
    
    def __init__(self):
        self.bodies: List[CelestialBody] = []
        self.time: float = 0.0
        self.collisions: List[Tuple[CelestialBody, CelestialBody]] = []
    
    def add_body(self, body: CelestialBody):
        self.bodies.append(body)
    
    def remove_body(self, body: CelestialBody):
        if body in self.bodies:
            self.bodies.remove(body)
    
    def calculate_gravitational_force(self, body1: CelestialBody, body2: CelestialBody) -> Vector3:
        dx = body2.position.x - body1.position.x
        dy = body2.position.y - body1.position.y
        dz = body2.position.z - body1.position.z
        
        dist_sq = dx ** 2 + dy ** 2 + dz ** 2 + self.SOFTENING ** 2
        dist = np.sqrt(dist_sq)
        
        force = self.G * body1.mass * body2.mass / dist_sq
        
        fx = force * dx / dist
        fy = force * dy / dist
        fz = force * dz / dist
        
        return Vector3(fx, fy, fz)
    
    def calculate_net_force(self, body: CelestialBody) -> Vector3:
        net_force = Vector3(0, 0, 0)
        for other in self.bodies:
            if other != body:
                force = self.calculate_gravitational_force(body, other)
                net_force = net_force + force
        return net_force
    
    def check_collision(self, body1: CelestialBody, body2: CelestialBody) -> bool:
        dx = body2.position.x - body1.position.x
        dy = body2.position.y - body1.position.y
        dz = body2.position.z - body1.position.z
        dist = np.sqrt(dx ** 2 + dy ** 2 + dz ** 2)
        return dist < (body1.radius + body2.radius)
    
    def update(self, dt: float):
        self.collisions = []
        
        # Calculate forces for all bodies
        forces = []
        for body in self.bodies:
            forces.append(self.calculate_net_force(body))
        
        # Update velocities
        for i, body in enumerate(self.bodies):
            if body.mass > 0:
                acceleration = forces[i] / body.mass
                body.velocity = body.velocity + acceleration * dt
        
        # Update positions
        for body in self.bodies:
            body.position = body.position + body.velocity * dt
            
            # Update trail
            body.trail.append(Vector3(body.position.x, body.position.y, body.position.z))
            if len(body.trail) > 100:
                body.trail.pop(0)
        
        # Check collisions
        for i in range(len(self.bodies)):
            for j in range(i + 1, len(self.bodies)):
                if self.check_collision(self.bodies[i], self.bodies[j]):
                    self.collisions.append((self.bodies[i], self.bodies[j]))
        
        self.time += dt
    
    def get_planet(self) -> Optional[CelestialBody]:
        for body in self.bodies:
            if not body.is_star and not body.is_fragment:
                return body
        return None
    
    def get_stars(self) -> List[CelestialBody]:
        return [body for body in self.bodies if body.is_star]
    
    def calculate_planet_temperature(self) -> float:
        planet = self.get_planet()
        if not planet:
            return 0.0
        
        stars = self.get_stars()
        total_brightness = 0.0
        
        for star in stars:
            dx = star.position.x - planet.position.x
            dy = star.position.y - planet.position.y
            dz = star.position.z - planet.position.z
            dist_sq = dx ** 2 + dy ** 2 + dz ** 2
            if dist_sq > 0:
                brightness = star.mass / dist_sq
                total_brightness += brightness
        
        # Convert brightness to temperature (simplified model)
        # Base temperature around 20°C, adjusted by brightness
        base_temp = 20.0
        temp = base_temp + (total_brightness * 10 - 50)
        
        return temp
    
    def randomize_system(self):
        self.bodies = []
        self.time = 0.0
        
        # Create three stars
        star_names = ['α', 'β', 'γ']
        star_colors = [
            (1.0, 0.3, 0.0),  # Red
            (1.0, 0.7, 0.0),  # Orange
            (0.3, 0.5, 1.0)   # Blue
        ]
        
        for i in range(3):
            mass = random.uniform(5000, 30000)
            angle = random.uniform(0, 2 * np.pi)
            radius = random.uniform(30, 80)
            pos = Vector3(
                np.cos(angle) * radius,
                np.sin(angle) * radius,
                random.uniform(-20, 20)
            )
            vel = Vector3(
                -np.sin(angle) * random.uniform(0.5, 1.5),
                np.cos(angle) * random.uniform(0.5, 1.5),
                random.uniform(-0.2, 0.2)
            )
            
            star = CelestialBody(
                name=star_names[i],
                mass=mass,
                position=pos,
                velocity=vel,
                radius=mass / 2000,
                color=star_colors[i],
                is_star=True
            )
            self.add_body(star)
        
        # Create planet
        planet = CelestialBody(
            name='P',
            mass=100,
            position=Vector3(0, 0, 0),
            velocity=Vector3(random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5), random.uniform(-0.2, 0.2)),
            radius=3,
            color=(0.2, 0.8, 0.4),
            is_star=False
        )
        self.add_body(planet)
    
    def reset(self):
        self.time = 0.0
        for body in self.bodies:
            body.trail = [Vector3(body.position.x, body.position.y, body.position.z)]
