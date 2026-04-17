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
                # 降低亮度影响，让温度更温和
                brightness = star.mass / (dist_sq * 50)  # 分母增大，降低影响
                total_brightness += brightness
        
        # 更温和的温度计算
        base_temp = 20.0
        temp = base_temp + (total_brightness * 50 - 30)  # 更温和的范围
        
        # 限制温度范围，避免极端值
        temp = max(-80, min(120, temp))
        
        return temp
    
    @staticmethod
    def hex_to_rgb(hex_color):
        hex_color = hex_color.lstrip('#')
        r = int(hex_color[0:2], 16) / 255.0
        g = int(hex_color[2:4], 16) / 255.0
        b = int(hex_color[4:6], 16) / 255.0
        return (r, g, b)
    
    @staticmethod
    def get_spectral_color(mass):
        spectral_types = [
            {'name': 'M', 'minMass': 1000, 'maxMass': 3000, 'color': '#FF4500'},
            {'name': 'K', 'minMass': 3000, 'maxMass': 8000, 'color': '#FFA500'},
            {'name': 'G', 'minMass': 8000, 'maxMass': 12000, 'color': '#FFD700'},
            {'name': 'F', 'minMass': 12000, 'maxMass': 16000, 'color': '#FFFACD'},
            {'name': 'A', 'minMass': 16000, 'maxMass': 25000, 'color': '#FFFFFF'},
            {'name': 'B', 'minMass': 25000, 'maxMass': 40000, 'color': '#87CEEB'},
            {'name': 'O', 'minMass': 40000, 'maxMass': 50000, 'color': '#4169E1'}
        ]
        
        # Find matching spectral type
        for st in spectral_types:
            if st['minMass'] <= mass <= st['maxMass']:
                return PhysicsEngine.hex_to_rgb(st['color'])
        
        if mass < spectral_types[0]['minMass']:
            return PhysicsEngine.hex_to_rgb(spectral_types[0]['color'])
        else:
            return PhysicsEngine.hex_to_rgb(spectral_types[-1]['color'])
    
    def randomize_system(self):
        self.bodies = []
        self.time = 0.0
        
        # 尝试多次，找到温度合适的配置
        max_attempts = 100
        valid_config_found = False
        
        spectral_types = [
            {'name': 'M', 'minMass': 1000, 'maxMass': 3000},
            {'name': 'K', 'minMass': 3000, 'maxMass': 8000},
            {'name': 'G', 'minMass': 8000, 'maxMass': 12000},
            {'name': 'F', 'minMass': 12000, 'maxMass': 16000},
            {'name': 'A', 'minMass': 16000, 'maxMass': 25000},
            {'name': 'B', 'minMass': 25000, 'maxMass': 40000},
            {'name': 'O', 'minMass': 40000, 'maxMass': 50000}
        ]
        
        star_names = ['α', 'β', 'γ']
        
        for attempt in range(max_attempts):
            self.bodies = []
            system_size = random.uniform(100, 400)
            
            # Create three stars
            for i in range(3):
                spectral_type = random.choice(spectral_types)
                mass = random.uniform(spectral_type['minMass'], spectral_type['maxMass'])
                
                distance = random.uniform(0, system_size)
                theta = random.uniform(0, 2 * np.pi)
                phi = random.uniform(0, np.pi)
                
                pos = Vector3(
                    distance * np.sin(phi) * np.cos(theta),
                    distance * np.sin(phi) * np.sin(theta),
                    distance * np.cos(phi)
                )
                
                speed = random.uniform(5, 20)
                v_theta = random.uniform(0, 2 * np.pi)
                v_phi = random.uniform(0, np.pi)
                
                vel = Vector3(
                    speed * np.sin(v_phi) * np.cos(v_theta),
                    speed * np.sin(v_phi) * np.sin(v_theta),
                    speed * np.cos(v_phi)
                )
                
                color = self.get_spectral_color(mass)
                radius = np.cbrt(mass) * 0.5
                
                star = CelestialBody(
                    name=star_names[i],
                    mass=mass,
                    position=pos,
                    velocity=vel,
                    radius=radius,
                    color=color,
                    is_star=True
                )
                self.add_body(star)
            
            # Create planet
            planet_mass = random.uniform(5, 55)
            distance = random.uniform(0, system_size)
            theta = random.uniform(0, 2 * np.pi)
            phi = random.uniform(0, np.pi)
            
            pos = Vector3(
                distance * np.sin(phi) * np.cos(theta),
                distance * np.sin(phi) * np.sin(theta),
                distance * np.cos(phi)
            )
            
            speed = random.uniform(5, 20)
            v_theta = random.uniform(0, 2 * np.pi)
            v_phi = random.uniform(0, np.pi)
            
            vel = Vector3(
                speed * np.sin(v_phi) * np.cos(v_theta),
                speed * np.sin(v_phi) * np.sin(v_theta),
                speed * np.cos(v_phi)
            )
            
            planet = CelestialBody(
                name='P',
                mass=planet_mass,
                position=pos,
                velocity=vel,
                radius=np.cbrt(planet_mass) * 0.5,
                color=self.hex_to_rgb('#00FFFF'),
                is_star=False
            )
            self.add_body(planet)
            
            # Check if temperature is reasonable
            temperature = self.calculate_planet_temperature()
            if -100 <= temperature <= 100:
                valid_config_found = True
                break
        
        # 如果找不到合适的配置，使用当前配置
        if not valid_config_found:
            print("Warning: Could not find ideal temperature configuration, using last attempt")
    
    def reset(self):
        self.time = 0.0
        for body in self.bodies:
            body.trail = [Vector3(body.position.x, body.position.y, body.position.z)]
