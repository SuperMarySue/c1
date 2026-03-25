import pygame
import math
import random
from enum import Enum
from dataclasses import dataclass
from typing import List, Optional, Tuple

pygame.init()
pygame.mixer.init()

SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60

class GameState(Enum):
    MENU = "menu"
    PLAYING = "playing"
    PAUSED = "paused"
    GAME_OVER = "game_over"
    VICTORY = "victory"
    WARP = "warp"

class ShipState(Enum):
    NORMAL = "normal"
    BOOST = "boost"
    BRAKE = "brake"
    TURNING = "turning"
    ATTACKING = "attacking"

class EnemyState(Enum):
    PATROL = "patrol"
    CHASE = "chase"
    ATTACK = "attack"
    FLEE = "flee"

class EnemyType(Enum):
    SCOUT = "scout"
    FIGHTER = "fighter"
    BOSS = "boss"

class ResourceType(Enum):
    ORE = "ore"
    FUEL = "fuel"
    ENERGY = "energy"

@dataclass
class Colors:
    WHITE = (255, 255, 255)
    BLACK = (0, 0, 0)
    RED = (255, 50, 50)
    GREEN = (50, 255, 50)
    BLUE = (50, 150, 255)
    YELLOW = (255, 255, 50)
    ORANGE = (255, 165, 0)
    PURPLE = (200, 50, 255)
    CYAN = (50, 255, 255)
    DARK_BLUE = (10, 20, 40)
    GRAY = (100, 100, 100)
    DARK_GRAY = (50, 50, 50)

COLORS = Colors()

class Star:
    def __init__(self, x: float, y: float, size: int, brightness: int):
        self.x = x
        self.y = y
        self.size = size
        self.brightness = brightness
        self.twinkle_speed = random.uniform(0.02, 0.08)
        self.twinkle_offset = random.uniform(0, math.pi * 2)
    
    def update(self, dt: float):
        self.twinkle_offset += self.twinkle_speed
    
    def draw(self, screen: pygame.Surface, camera_x: float, camera_y: float):
        parallax = 0.3
        screen_x = self.x - camera_x * parallax
        screen_y = self.y - camera_y * parallax
        
        if -10 < screen_x < SCREEN_WIDTH + 10 and -10 < screen_y < SCREEN_HEIGHT + 10:
            twinkle = int(self.brightness * (0.7 + 0.3 * math.sin(self.twinkle_offset)))
            color = (twinkle, twinkle, twinkle)
            pygame.draw.circle(screen, color, (int(screen_x), int(screen_y)), self.size)

class Bullet:
    def __init__(self, x: float, y: float, angle: float, speed: float, 
                 damage: int, is_player: bool, color: Tuple[int, int, int] = COLORS.CYAN):
        self.x = x
        self.y = y
        self.angle = angle
        self.speed = speed
        self.damage = damage
        self.is_player = is_player
        self.color = color
        self.radius = 4 if is_player else 3
        self.lifetime = 120
    
    def update(self, dt: float):
        self.x += math.cos(self.angle) * self.speed * dt * 60
        self.y += math.sin(self.angle) * self.speed * dt * 60
        self.lifetime -= 1
    
    def draw(self, screen: pygame.Surface, camera_x: float, camera_y: float):
        screen_x = self.x - camera_x
        screen_y = self.y - camera_y
        
        if 0 < screen_x < SCREEN_WIDTH and 0 < screen_y < SCREEN_HEIGHT:
            pygame.draw.circle(screen, self.color, (int(screen_x), int(screen_y)), self.radius)
            glow_color = tuple(min(255, c + 50) for c in self.color)
            pygame.draw.circle(screen, glow_color, (int(screen_x), int(screen_y)), self.radius - 1)

class Resource:
    def __init__(self, x: float, y: float, resource_type: ResourceType):
        self.x = x
        self.y = y
        self.resource_type = resource_type
        self.radius = 12
        self.amount = random.randint(10, 30)
        self.pulse_offset = random.uniform(0, math.pi * 2)
        
        self.colors = {
            ResourceType.ORE: COLORS.YELLOW,
            ResourceType.FUEL: COLORS.ORANGE,
            ResourceType.ENERGY: COLORS.CYAN
        }
    
    def update(self, dt: float):
        self.pulse_offset += 0.1
    
    def draw(self, screen: pygame.Surface, camera_x: float, camera_y: float):
        screen_x = self.x - camera_x
        screen_y = self.y - camera_y
        
        if -20 < screen_x < SCREEN_WIDTH + 20 and -20 < screen_y < SCREEN_HEIGHT + 20:
            pulse = 1.0 + 0.2 * math.sin(self.pulse_offset)
            radius = int(self.radius * pulse)
            color = self.colors[self.resource_type]
            
            pygame.draw.circle(screen, color, (int(screen_x), int(screen_y)), radius)
            pygame.draw.circle(screen, COLORS.WHITE, (int(screen_x), int(screen_y)), radius - 4)

class Asteroid:
    def __init__(self, x: float, y: float, size: int):
        self.x = x
        self.y = y
        self.size = size
        self.radius = size * 8
        self.health = size * 20
        self.max_health = self.health
        self.angle = random.uniform(0, math.pi * 2)
        self.rotation_speed = random.uniform(-0.02, 0.02)
        self.velocity_x = random.uniform(-0.5, 0.5)
        self.velocity_y = random.uniform(-0.5, 0.5)
        self.vertices = self._generate_vertices()
    
    def _generate_vertices(self) -> List[Tuple[float, float]]:
        vertices = []
        num_vertices = random.randint(7, 12)
        for i in range(num_vertices):
            angle = (2 * math.pi * i) / num_vertices
            distance = self.radius * random.uniform(0.7, 1.0)
            vertices.append((distance * math.cos(angle), distance * math.sin(angle)))
        return vertices
    
    def update(self, dt: float):
        self.x += self.velocity_x * dt * 60
        self.y += self.velocity_y * dt * 60
        self.angle += self.rotation_speed
    
    def draw(self, screen: pygame.Surface, camera_x: float, camera_y: float):
        screen_x = self.x - camera_x
        screen_y = self.y - camera_y
        
        if -self.radius < screen_x < SCREEN_WIDTH + self.radius and \
           -self.radius < screen_y < SCREEN_HEIGHT + self.radius:
            rotated_vertices = []
            for vx, vy in self.vertices:
                rx = vx * math.cos(self.angle) - vy * math.sin(self.angle) + screen_x
                ry = vx * math.sin(self.angle) + vy * math.cos(self.angle) + screen_y
                rotated_vertices.append((rx, ry))
            
            pygame.draw.polygon(screen, COLORS.GRAY, rotated_vertices)
            pygame.draw.polygon(screen, COLORS.DARK_GRAY, rotated_vertices, 2)

class Ship:
    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y
        self.angle = -math.pi / 2
        self.velocity_x = 0.0
        self.velocity_y = 0.0
        self.state = ShipState.NORMAL
        self.base_speed = 5.0
        self.max_speed = 8.0
        
        self.health = 100
        self.max_health = 100
        self.shield = 50
        self.max_shield = 50
        self.fuel = 100
        self.max_fuel = 100
        self.energy = 100
        self.max_energy = 100
        
        self.resources = {"ore": 0, "fuel": 0, "energy": 0}
        self.total_resources = 0
        
        self.weapon_power = 10
        self.fire_rate = 0.15
        self.last_shot = 0
        
        self.invincible_time = 0
        self.size = 20
    
    def update(self, dt: float, keys_pressed: dict):
        if self.invincible_time > 0:
            self.invincible_time -= dt
        
        speed_multiplier = 1.0
        self.state = ShipState.NORMAL
        
        if keys_pressed.get(pygame.K_LSHIFT) or keys_pressed.get(pygame.K_RSHIFT):
            if self.fuel > 0:
                speed_multiplier = 1.5
                self.state = ShipState.BOOST
                self.fuel -= 0.3 * dt * 60
        
        if keys_pressed.get(pygame.K_LCTRL) or keys_pressed.get(pygame.K_RCTRL):
            speed_multiplier = 0.3
            self.state = ShipState.BRAKE
        
        move_x = 0
        move_y = 0
        
        if keys_pressed.get(pygame.K_w) or keys_pressed.get(pygame.K_UP):
            move_y -= 1
        if keys_pressed.get(pygame.K_s) or keys_pressed.get(pygame.K_DOWN):
            move_y += 1
        if keys_pressed.get(pygame.K_a) or keys_pressed.get(pygame.K_LEFT):
            move_x -= 1
        if keys_pressed.get(pygame.K_d) or keys_pressed.get(pygame.K_RIGHT):
            move_x += 1
        
        if move_x != 0 or move_y != 0:
            target_angle = math.atan2(move_y, move_x)
            angle_diff = target_angle - self.angle
            while angle_diff > math.pi:
                angle_diff -= 2 * math.pi
            while angle_diff < -math.pi:
                angle_diff += 2 * math.pi
            
            turn_speed = 0.15
            if abs(angle_diff) > turn_speed:
                self.angle += turn_speed if angle_diff > 0 else -turn_speed
                self.state = ShipState.TURNING
            else:
                self.angle = target_angle
            
            speed = self.base_speed * speed_multiplier
            self.velocity_x = math.cos(self.angle) * speed
            self.velocity_y = math.sin(self.angle) * speed
        else:
            friction = 0.95
            self.velocity_x *= friction
            self.velocity_y *= friction
        
        self.x += self.velocity_x * dt * 60
        self.y += self.velocity_y * dt * 60
    
    def shoot(self, current_time: float) -> Optional[Bullet]:
        if current_time - self.last_shot >= self.fire_rate:
            self.last_shot = current_time
            self.state = ShipState.ATTACKING
            bullet_x = self.x + math.cos(self.angle) * 25
            bullet_y = self.y + math.sin(self.angle) * 25
            return Bullet(bullet_x, bullet_y, self.angle, 12, self.weapon_power, True, COLORS.CYAN)
        return None
    
    def take_damage(self, damage: int):
        if self.invincible_time > 0:
            return
        
        if self.shield > 0:
            shield_damage = min(self.shield, damage)
            self.shield -= shield_damage
            damage -= shield_damage
        
        if damage > 0:
            self.health -= damage
        
        self.invincible_time = 0.5
        self.velocity_x *= 0.5
        self.velocity_y *= 0.5
    
    def collect_resource(self, resource: Resource):
        self.resources[resource.resource_type.value] += resource.amount
        self.total_resources += resource.amount
        
        if resource.resource_type == ResourceType.FUEL:
            self.fuel = min(self.max_fuel, self.fuel + resource.amount * 0.5)
        elif resource.resource_type == ResourceType.ENERGY:
            self.energy = min(self.max_energy, self.energy + resource.amount * 0.5)
    
    def draw(self, screen: pygame.Surface, camera_x: float, camera_y: float):
        screen_x = self.x - camera_x
        screen_y = self.y - camera_y
        
        if self.invincible_time > 0 and int(self.invincible_time * 10) % 2 == 0:
            return
        
        cos_a = math.cos(self.angle)
        sin_a = math.sin(self.angle)
        
        points = [
            (25, 0),
            (-15, -15),
            (-10, 0),
            (-15, 15)
        ]
        
        transformed_points = []
        for px, py in points:
            rx = px * cos_a - py * sin_a + screen_x
            ry = px * sin_a + py * cos_a + screen_y
            transformed_points.append((rx, ry))
        
        pygame.draw.polygon(screen, COLORS.BLUE, transformed_points)
        pygame.draw.polygon(screen, COLORS.CYAN, transformed_points, 2)
        
        if self.state == ShipState.BOOST:
            flame_points = [
                (-10, -8),
                (-25 - random.randint(0, 10), 0),
                (-10, 8)
            ]
            transformed_flame = []
            for px, py in flame_points:
                rx = px * cos_a - py * sin_a + screen_x
                ry = px * sin_a + py * cos_a + screen_y
                transformed_flame.append((rx, ry))
            pygame.draw.polygon(screen, COLORS.ORANGE, transformed_flame)

class Enemy:
    def __init__(self, x: float, y: float, enemy_type: EnemyType, galaxy_id: int = 0):
        self.x = x
        self.y = y
        self.enemy_type = enemy_type
        self.galaxy_id = galaxy_id
        self.state = EnemyState.PATROL
        self.angle = random.uniform(0, math.pi * 2)
        
        self.setup_by_type()
        
        self.patrol_target = self._get_patrol_target()
        self.last_shot = 0
        self.state_timer = 0
        self.attack_cooldown = 0
    
    def setup_by_type(self):
        if self.enemy_type == EnemyType.SCOUT:
            self.health = 30
            self.max_health = 30
            self.speed = 4.0
            self.damage = 5
            self.fire_rate = 2.0
            self.size = 15
            self.color = COLORS.RED
            self.detection_range = 300
            self.attack_range = 250
            self.score_value = 50
        elif self.enemy_type == EnemyType.FIGHTER:
            self.health = 60
            self.max_health = 60
            self.speed = 3.0
            self.damage = 10
            self.fire_rate = 1.0
            self.size = 20
            self.color = COLORS.ORANGE
            self.detection_range = 400
            self.attack_range = 350
            self.score_value = 100
        else:
            self.health = 500
            self.max_health = 500
            self.speed = 2.0
            self.damage = 20
            self.fire_rate = 0.5
            self.size = 50
            self.color = COLORS.PURPLE
            self.detection_range = 600
            self.attack_range = 500
            self.score_value = 1000
            self.attack_pattern = 0
            self.pattern_timer = 0
    
    def _get_patrol_target(self) -> Tuple[float, float]:
        return (
            self.x + random.uniform(-200, 200),
            self.y + random.uniform(-200, 200)
        )
    
    def update(self, dt: float, player_x: float, player_y: float, current_time: float) -> Optional[Bullet]:
        self.state_timer += dt
        self.attack_cooldown -= dt
        
        distance_to_player = math.sqrt((player_x - self.x) ** 2 + (player_y - self.y) ** 2)
        angle_to_player = math.atan2(player_y - self.y, player_x - self.x)
        
        if self.health < self.max_health * 0.2:
            self.state = EnemyState.FLEE
        elif distance_to_player < self.attack_range and self.state != EnemyState.FLEE:
            self.state = EnemyState.ATTACK
        elif distance_to_player < self.detection_range:
            self.state = EnemyState.CHASE
        
        bullet = None
        
        if self.state == EnemyState.PATROL:
            self._patrol(dt)
        elif self.state == EnemyState.CHASE:
            self._chase(dt, angle_to_player)
        elif self.state == EnemyState.ATTACK:
            bullet = self._attack(dt, angle_to_player, current_time)
        elif self.state == EnemyState.FLEE:
            self._flee(dt, angle_to_player)
        
        return bullet
    
    def _patrol(self, dt: float):
        dx = self.patrol_target[0] - self.x
        dy = self.patrol_target[1] - self.y
        distance = math.sqrt(dx ** 2 + dy ** 2)
        
        if distance < 50:
            self.patrol_target = self._get_patrol_target()
        else:
            self.angle = math.atan2(dy, dx)
            self.x += math.cos(self.angle) * self.speed * dt * 60
            self.y += math.sin(self.angle) * self.speed * dt * 60
    
    def _chase(self, dt: float, angle_to_player: float):
        self.angle = angle_to_player
        self.x += math.cos(self.angle) * self.speed * dt * 60
        self.y += math.sin(self.angle) * self.speed * dt * 60
    
    def _attack(self, dt: float, angle_to_player: float, current_time: float) -> Optional[Bullet]:
        self.angle = angle_to_player
        
        if self.enemy_type == EnemyType.BOSS:
            return self._boss_attack(dt, current_time)
        else:
            if current_time - self.last_shot >= self.fire_rate:
                self.last_shot = current_time
                return Bullet(self.x, self.y, self.angle, 8, self.damage, False, COLORS.RED)
        return None
    
    def _boss_attack(self, dt: float, current_time: float) -> Optional[Bullet]:
        self.pattern_timer += dt
        
        if self.pattern_timer > 3:
            self.pattern_timer = 0
            self.attack_pattern = (self.attack_pattern + 1) % 3
        
        if self.attack_pattern == 0:
            if current_time - self.last_shot >= self.fire_rate:
                self.last_shot = current_time
                return Bullet(self.x, self.y, self.angle, 10, self.damage, False, COLORS.PURPLE)
        elif self.attack_pattern == 1:
            if current_time - self.last_shot >= self.fire_rate * 0.5:
                self.last_shot = current_time
                spread = random.uniform(-0.3, 0.3)
                return Bullet(self.x, self.y, self.angle + spread, 12, self.damage * 0.7, False, COLORS.RED)
        else:
            if current_time - self.last_shot >= self.fire_rate * 0.3:
                self.last_shot = current_time
                angle_offset = random.uniform(0, math.pi * 2)
                return Bullet(self.x, self.y, angle_offset, 6, self.damage * 0.5, False, COLORS.ORANGE)
        
        return None
    
    def _flee(self, dt: float, angle_to_player: float):
        flee_angle = angle_to_player + math.pi
        self.angle = flee_angle
        self.x += math.cos(self.angle) * self.speed * 1.5 * dt * 60
        self.y += math.sin(self.angle) * self.speed * 1.5 * dt * 60
    
    def take_damage(self, damage: int):
        self.health -= damage
    
    def draw(self, screen: pygame.Surface, camera_x: float, camera_y: float):
        screen_x = self.x - camera_x
        screen_y = self.y - camera_y
        
        if -self.size < screen_x < SCREEN_WIDTH + self.size and \
           -self.size < screen_y < SCREEN_HEIGHT + self.size:
            
            if self.enemy_type == EnemyType.SCOUT:
                self._draw_scout(screen, screen_x, screen_y)
            elif self.enemy_type == EnemyType.FIGHTER:
                self._draw_fighter(screen, screen_x, screen_y)
            else:
                self._draw_boss(screen, screen_x, screen_y)
    
    def _draw_scout(self, screen: pygame.Surface, x: float, y: float):
        points = [
            (self.size, 0),
            (-self.size, -self.size),
            (-self.size * 0.5, 0),
            (-self.size, self.size)
        ]
        transformed = []
        for px, py in points:
            rx = px * math.cos(self.angle) - py * math.sin(self.angle) + x
            ry = px * math.sin(self.angle) + py * math.cos(self.angle) + y
            transformed.append((rx, ry))
        pygame.draw.polygon(screen, self.color, transformed)
    
    def _draw_fighter(self, screen: pygame.Surface, x: float, y: float):
        points = [
            (self.size, 0),
            (-self.size * 0.5, -self.size),
            (-self.size, 0),
            (-self.size * 0.5, self.size)
        ]
        transformed = []
        for px, py in points:
            rx = px * math.cos(self.angle) - py * math.sin(self.angle) + x
            ry = px * math.sin(self.angle) + py * math.cos(self.angle) + y
            transformed.append((rx, ry))
        pygame.draw.polygon(screen, self.color, transformed)
        pygame.draw.polygon(screen, COLORS.WHITE, transformed, 2)
    
    def _draw_boss(self, screen: pygame.Surface, x: float, y: float):
        pygame.draw.circle(screen, self.color, (int(x), int(y)), self.size)
        pygame.draw.circle(screen, COLORS.WHITE, (int(x), int(y)), self.size, 3)
        
        for i in range(4):
            angle = self.angle + i * math.pi / 2
            px = x + math.cos(angle) * self.size * 0.7
            py = y + math.sin(angle) * self.size * 0.7
            pygame.draw.circle(screen, COLORS.RED, (int(px), int(py)), 8)
        
        health_ratio = self.health / self.max_health
        bar_width = self.size * 2
        bar_height = 6
        pygame.draw.rect(screen, COLORS.DARK_GRAY, 
                        (x - bar_width / 2, y - self.size - 15, bar_width, bar_height))
        pygame.draw.rect(screen, COLORS.RED, 
                        (x - bar_width / 2, y - self.size - 15, bar_width * health_ratio, bar_height))

class Galaxy:
    def __init__(self, galaxy_id: int, name: str, color: Tuple[int, int, int]):
        self.galaxy_id = galaxy_id
        self.name = name
        self.color = color
        self.enemies: List[Enemy] = []
        self.asteroids: List[Asteroid] = []
        self.resources: List[Resource] = []
        self.boss_spawned = False
        self.boss_defeated = False
        self.width = 3000
        self.height = 3000
        
        self._generate_content()
    
    def _generate_content(self):
        for _ in range(15):
            x = random.uniform(100, self.width - 100)
            y = random.uniform(100, self.height - 100)
            size = random.randint(2, 5)
            self.asteroids.append(Asteroid(x, y, size))
        
        enemy_count = 5 + self.galaxy_id * 3
        for _ in range(enemy_count):
            x = random.uniform(200, self.width - 200)
            y = random.uniform(200, self.height - 200)
            enemy_type = random.choice([EnemyType.SCOUT, EnemyType.FIGHTER])
            self.enemies.append(Enemy(x, y, enemy_type, self.galaxy_id))
        
        for _ in range(20):
            x = random.uniform(100, self.width - 100)
            y = random.uniform(100, self.height - 100)
            resource_type = random.choice(list(ResourceType))
            self.resources.append(Resource(x, y, resource_type))
    
    def spawn_boss(self, player_x: float, player_y: float):
        if not self.boss_spawned and not self.boss_defeated:
            self.boss_spawned = True
            offset_x = random.choice([-400, 400])
            offset_y = random.choice([-400, 400])
            boss = Enemy(player_x + offset_x, player_y + offset_y, EnemyType.BOSS, self.galaxy_id)
            self.enemies.append(boss)

class UI:
    def __init__(self):
        self.font_large = pygame.font.Font(None, 48)
        self.font_medium = pygame.font.Font(None, 32)
        self.font_small = pygame.font.Font(None, 24)
    
    def draw_hud(self, screen: pygame.Surface, ship: Ship, score: int, galaxy_name: str):
        self._draw_health_bar(screen, ship)
        self._draw_shield_bar(screen, ship)
        self._draw_fuel_bar(screen, ship)
        self._draw_top_info(screen, ship, score, galaxy_name)
        self._draw_minimap(screen, ship)
        self._draw_weapon_bar(screen, ship)
    
    def _draw_health_bar(self, screen: pygame.Surface, ship: Ship):
        bar_width = 200
        bar_height = 20
        x, y = 20, 50
        
        pygame.draw.rect(screen, COLORS.DARK_GRAY, (x, y, bar_width, bar_height))
        health_width = (ship.health / ship.max_health) * bar_width
        pygame.draw.rect(screen, COLORS.RED, (x, y, health_width, bar_height))
        pygame.draw.rect(screen, COLORS.WHITE, (x, y, bar_width, bar_height), 2)
        
        text = self.font_small.render(f"HP: {int(ship.health)}/{ship.max_health}", True, COLORS.WHITE)
        screen.blit(text, (x + 5, y + 2))
    
    def _draw_shield_bar(self, screen: pygame.Surface, ship: Ship):
        bar_width = 200
        bar_height = 15
        x, y = 20, 75
        
        pygame.draw.rect(screen, COLORS.DARK_GRAY, (x, y, bar_width, bar_height))
        shield_width = (ship.shield / ship.max_shield) * bar_width
        pygame.draw.rect(screen, COLORS.CYAN, (x, y, shield_width, bar_height))
        pygame.draw.rect(screen, COLORS.WHITE, (x, y, bar_width, bar_height), 2)
        
        text = self.font_small.render(f"Shield: {int(ship.shield)}", True, COLORS.WHITE)
        screen.blit(text, (x + 5, y))
    
    def _draw_fuel_bar(self, screen: pygame.Surface, ship: Ship):
        bar_width = 200
        bar_height = 15
        x, y = 20, 95
        
        pygame.draw.rect(screen, COLORS.DARK_GRAY, (x, y, bar_width, bar_height))
        fuel_width = (ship.fuel / ship.max_fuel) * bar_width
        pygame.draw.rect(screen, COLORS.ORANGE, (x, y, fuel_width, bar_height))
        pygame.draw.rect(screen, COLORS.WHITE, (x, y, bar_width, bar_height), 2)
        
        text = self.font_small.render(f"Fuel: {int(ship.fuel)}", True, COLORS.WHITE)
        screen.blit(text, (x + 5, y))
    
    def _draw_top_info(self, screen: pygame.Surface, ship: Ship, score: int, galaxy_name: str):
        score_text = self.font_medium.render(f"Score: {score}", True, COLORS.WHITE)
        screen.blit(score_text, (SCREEN_WIDTH // 2 - score_text.get_width() // 2, 10))
        
        resources_text = self.font_small.render(f"Resources: {ship.total_resources}/1000", True, COLORS.YELLOW)
        screen.blit(resources_text, (SCREEN_WIDTH // 2 - resources_text.get_width() // 2, 40))
        
        galaxy_text = self.font_small.render(f"Galaxy: {galaxy_name}", True, COLORS.CYAN)
        screen.blit(galaxy_text, (SCREEN_WIDTH // 2 - galaxy_text.get_width() // 2, 60))
    
    def _draw_minimap(self, screen: pygame.Surface, ship: Ship, galaxy: Galaxy = None):
        map_size = 150
        map_x = SCREEN_WIDTH - map_size - 20
        map_y = 20
        
        pygame.draw.rect(screen, (20, 30, 50), (map_x, map_y, map_size, map_size))
        pygame.draw.rect(screen, COLORS.WHITE, (map_x, map_y, map_size, map_size), 2)
        
        if galaxy:
            scale = map_size / max(galaxy.width, galaxy.height)
            
            for asteroid in galaxy.asteroids:
                ax = map_x + asteroid.x * scale
                ay = map_y + asteroid.y * scale
                pygame.draw.circle(screen, COLORS.GRAY, (int(ax), int(ay)), 2)
            
            for enemy in galaxy.enemies:
                ex = map_x + enemy.x * scale
                ey = map_y + enemy.y * scale
                color = COLORS.PURPLE if enemy.enemy_type == EnemyType.BOSS else COLORS.RED
                pygame.draw.circle(screen, color, (int(ex), int(ey)), 3)
            
            for resource in galaxy.resources:
                rx = map_x + resource.x * scale
                ry = map_y + resource.y * scale
                pygame.draw.circle(screen, COLORS.YELLOW, (int(rx), int(ry)), 2)
        
        player_x = map_x + ship.x * (map_size / 3000)
        player_y = map_y + ship.y * (map_size / 3000)
        pygame.draw.circle(screen, COLORS.GREEN, (int(player_x), int(player_y)), 4)
    
    def _draw_weapon_bar(self, screen: pygame.Surface, ship: Ship):
        bar_width = 300
        bar_height = 40
        x = SCREEN_WIDTH // 2 - bar_width // 2
        y = SCREEN_HEIGHT - bar_height - 20
        
        pygame.draw.rect(screen, COLORS.DARK_GRAY, (x, y, bar_width, bar_height))
        pygame.draw.rect(screen, COLORS.WHITE, (x, y, bar_width, bar_height), 2)
        
        weapon_text = self.font_medium.render(f"Weapon: Laser (Power: {ship.weapon_power})", True, COLORS.CYAN)
        screen.blit(weapon_text, (x + 10, y + 10))
    
    def draw_menu(self, screen: pygame.Surface):
        screen.fill(COLORS.DARK_BLUE)
        
        title = self.font_large.render("SPACE EXPLORER", True, COLORS.CYAN)
        screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 200))
        
        subtitle = self.font_medium.render("Explore 3 Galaxies, Collect 1000 Resources, Defeat All Bosses!", True, COLORS.WHITE)
        screen.blit(subtitle, (SCREEN_WIDTH // 2 - subtitle.get_width() // 2, 280))
        
        controls = [
            "Controls:",
            "WASD / Arrow Keys - Move",
            "SPACE - Fire Laser",
            "SHIFT - Boost (uses fuel)",
            "CTRL - Brake",
            "E - Interact / Warp to next galaxy",
            "ESC - Pause",
            "",
            "Press SPACE to Start"
        ]
        
        for i, line in enumerate(controls):
            text = self.font_small.render(line, True, COLORS.WHITE)
            screen.blit(text, (SCREEN_WIDTH // 2 - text.get_width() // 2, 350 + i * 25))
    
    def draw_pause(self, screen: pygame.Surface):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.fill(COLORS.BLACK)
        overlay.set_alpha(128)
        screen.blit(overlay, (0, 0))
        
        pause_text = self.font_large.render("PAUSED", True, COLORS.WHITE)
        screen.blit(pause_text, (SCREEN_WIDTH // 2 - pause_text.get_width() // 2, SCREEN_HEIGHT // 2 - 50))
        
        resume_text = self.font_medium.render("Press ESC to Resume", True, COLORS.WHITE)
        screen.blit(resume_text, (SCREEN_WIDTH // 2 - resume_text.get_width() // 2, SCREEN_HEIGHT // 2 + 20))
    
    def draw_game_over(self, screen: pygame.Surface, score: int):
        screen.fill(COLORS.DARK_BLUE)
        
        text = self.font_large.render("GAME OVER", True, COLORS.RED)
        screen.blit(text, (SCREEN_WIDTH // 2 - text.get_width() // 2, 250))
        
        score_text = self.font_medium.render(f"Final Score: {score}", True, COLORS.WHITE)
        screen.blit(score_text, (SCREEN_WIDTH // 2 - score_text.get_width() // 2, 350))
        
        restart_text = self.font_small.render("Press R to Restart or ESC for Menu", True, COLORS.WHITE)
        screen.blit(restart_text, (SCREEN_WIDTH // 2 - restart_text.get_width() // 2, 420))
    
    def draw_victory(self, screen: pygame.Surface, score: int):
        screen.fill(COLORS.DARK_BLUE)
        
        text = self.font_large.render("VICTORY!", True, COLORS.YELLOW)
        screen.blit(text, (SCREEN_WIDTH // 2 - text.get_width() // 2, 200))
        
        subtitle = self.font_medium.render("You reached the Unknown Frontier!", True, COLORS.CYAN)
        screen.blit(subtitle, (SCREEN_WIDTH // 2 - subtitle.get_width() // 2, 280))
        
        score_text = self.font_medium.render(f"Final Score: {score}", True, COLORS.WHITE)
        screen.blit(score_text, (SCREEN_WIDTH // 2 - score_text.get_width() // 2, 350))
        
        restart_text = self.font_small.render("Press R to Play Again or ESC for Menu", True, COLORS.WHITE)
        screen.blit(restart_text, (SCREEN_WIDTH // 2 - restart_text.get_width() // 2, 420))
    
    def draw_warp(self, screen: pygame.Surface, progress: float, next_galaxy: str):
        screen.fill(COLORS.BLACK)
        
        for i in range(100):
            x = random.randint(0, SCREEN_WIDTH)
            y = random.randint(0, SCREEN_HEIGHT)
            length = random.randint(20, 100)
            pygame.draw.line(screen, COLORS.WHITE, (x, y), (x + length, y), 1)
        
        warp_text = self.font_large.render("WARPING...", True, COLORS.CYAN)
        screen.blit(warp_text, (SCREEN_WIDTH // 2 - warp_text.get_width() // 2, SCREEN_HEIGHT // 2 - 50))
        
        galaxy_text = self.font_medium.render(f"Destination: {next_galaxy}", True, COLORS.WHITE)
        screen.blit(galaxy_text, (SCREEN_WIDTH // 2 - galaxy_text.get_width() // 2, SCREEN_HEIGHT // 2 + 20))
        
        bar_width = 400
        bar_height = 20
        x = SCREEN_WIDTH // 2 - bar_width // 2
        y = SCREEN_HEIGHT // 2 + 60
        pygame.draw.rect(screen, COLORS.DARK_GRAY, (x, y, bar_width, bar_height))
        pygame.draw.rect(screen, COLORS.CYAN, (x, y, bar_width * progress, bar_height))
        pygame.draw.rect(screen, COLORS.WHITE, (x, y, bar_width, bar_height), 2)

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Space Explorer")
        self.clock = pygame.time.Clock()
        
        self.state = GameState.MENU
        self.ui = UI()
        
        self.ship: Optional[Ship] = None
        self.galaxies: List[Galaxy] = []
        self.current_galaxy_index = 0
        self.bullets: List[Bullet] = []
        self.stars: List[Star] = []
        self.score = 0
        
        self.warp_progress = 0.0
        self.warp_timer = 0.0
        
        self._generate_stars()
        self._init_galaxies()
    
    def _generate_stars(self):
        for _ in range(200):
            x = random.uniform(0, 5000)
            y = random.uniform(0, 5000)
            size = random.randint(1, 3)
            brightness = random.randint(100, 255)
            self.stars.append(Star(x, y, size, brightness))
    
    def _init_galaxies(self):
        galaxy_data = [
            (0, "Alpha Centauri", COLORS.BLUE),
            (1, "Andromeda Sector", COLORS.GREEN),
            (2, "Unknown Frontier", COLORS.PURPLE)
        ]
        
        for gid, name, color in galaxy_data:
            self.galaxies.append(Galaxy(gid, name, color))
    
    def _start_new_game(self):
        self.ship = Ship(1500, 1500)
        self.current_galaxy_index = 0
        self.bullets = []
        self.score = 0
        self.state = GameState.PLAYING
        
        for galaxy in self.galaxies:
            galaxy.boss_spawned = False
            galaxy.boss_defeated = False
            galaxy.enemies.clear()
            galaxy.asteroids.clear()
            galaxy.resources.clear()
            galaxy._generate_content()
    
    def _get_current_galaxy(self) -> Galaxy:
        return self.galaxies[self.current_galaxy_index]
    
    def _check_collisions(self):
        galaxy = self._get_current_galaxy()
        
        for bullet in self.bullets[:]:
            if bullet.is_player:
                for enemy in galaxy.enemies[:]:
                    dist = math.sqrt((bullet.x - enemy.x) ** 2 + (bullet.y - enemy.y) ** 2)
                    if dist < enemy.size:
                        enemy.take_damage(bullet.damage)
                        if bullet in self.bullets:
                            self.bullets.remove(bullet)
                        
                        if enemy.health <= 0:
                            self.score += enemy.score_value
                            galaxy.enemies.remove(enemy)
                            if enemy.enemy_type == EnemyType.BOSS:
                                galaxy.boss_defeated = True
            else:
                if self.ship:
                    dist = math.sqrt((bullet.x - self.ship.x) ** 2 + (bullet.y - self.ship.y) ** 2)
                    if dist < self.ship.size:
                        self.ship.take_damage(bullet.damage)
                        if bullet in self.bullets:
                            self.bullets.remove(bullet)
        
        if self.ship:
            for asteroid in galaxy.asteroids:
                dist = math.sqrt((self.ship.x - asteroid.x) ** 2 + (self.ship.y - asteroid.y) ** 2)
                if dist < self.ship.size + asteroid.radius:
                    self.ship.take_damage(10)
                    asteroid.health -= 20
                    if asteroid.health <= 0:
                        galaxy.asteroids.remove(asteroid)
                        for _ in range(random.randint(1, 3)):
                            resource_type = random.choice(list(ResourceType))
                            galaxy.resources.append(Resource(asteroid.x, asteroid.y, resource_type))
            
            for resource in galaxy.resources[:]:
                dist = math.sqrt((self.ship.x - resource.x) ** 2 + (self.ship.y - resource.y) ** 2)
                if dist < self.ship.size + resource.radius:
                    self.ship.collect_resource(resource)
                    galaxy.resources.remove(resource)
            
            for enemy in galaxy.enemies:
                dist = math.sqrt((self.ship.x - enemy.x) ** 2 + (self.ship.y - enemy.y) ** 2)
                if dist < self.ship.size + enemy.size:
                    self.ship.take_damage(enemy.damage * 0.5)
    
    def _handle_warp(self, dt: float):
        self.warp_timer += dt
        self.warp_progress = min(1.0, self.warp_timer / 3.0)
        
        if self.warp_progress >= 1.0:
            self.current_galaxy_index += 1
            if self.current_galaxy_index >= len(self.galaxies):
                self.state = GameState.VICTORY
            else:
                self.ship.x = 1500
                self.ship.y = 1500
                self.state = GameState.PLAYING
                self.warp_progress = 0.0
                self.warp_timer = 0.0
    
    def update(self, dt: float):
        if self.state == GameState.PLAYING:
            keys = pygame.key.get_pressed()
            keys_dict = {k: keys[k] for k in range(len(keys)) if keys[k]}
            
            self.ship.update(dt, keys_dict)
            
            current_time = pygame.time.get_ticks() / 1000.0
            
            if keys[pygame.K_SPACE]:
                bullet = self.ship.shoot(current_time)
                if bullet:
                    self.bullets.append(bullet)
            
            galaxy = self._get_current_galaxy()
            
            for bullet in self.bullets:
                bullet.update(dt)
            self.bullets = [b for b in self.bullets if b.lifetime > 0]
            
            for enemy in galaxy.enemies:
                enemy_bullet = enemy.update(dt, self.ship.x, self.ship.y, current_time)
                if enemy_bullet:
                    self.bullets.append(enemy_bullet)
            
            for asteroid in galaxy.asteroids:
                asteroid.update(dt)
            
            for resource in galaxy.resources:
                resource.update(dt)
            
            self._check_collisions()
            
            if len(galaxy.enemies) <= 3 and not galaxy.boss_spawned:
                galaxy.spawn_boss(self.ship.x, self.ship.y)
            
            if self.ship.health <= 0:
                self.state = GameState.GAME_OVER
            
            if galaxy.boss_defeated and self.ship.total_resources >= 1000:
                if self.current_galaxy_index < len(self.galaxies) - 1:
                    self.state = GameState.WARP
                    self.warp_progress = 0.0
                    self.warp_timer = 0.0
                else:
                    self.state = GameState.VICTORY
        
        elif self.state == GameState.WARP:
            self._handle_warp(dt)
        
        for star in self.stars:
            star.update(dt)
    
    def draw(self):
        self.screen.fill(COLORS.DARK_BLUE)
        
        if self.state == GameState.MENU:
            self.ui.draw_menu(self.screen)
        
        elif self.state == GameState.PLAYING:
            galaxy = self._get_current_galaxy()
            camera_x = self.ship.x - SCREEN_WIDTH // 2
            camera_y = self.ship.y - SCREEN_HEIGHT // 2
            
            for star in self.stars:
                star.draw(self.screen, camera_x, camera_y)
            
            for asteroid in galaxy.asteroids:
                asteroid.draw(self.screen, camera_x, camera_y)
            
            for resource in galaxy.resources:
                resource.draw(self.screen, camera_x, camera_y)
            
            for enemy in galaxy.enemies:
                enemy.draw(self.screen, camera_x, camera_y)
            
            self.ship.draw(self.screen, camera_x, camera_y)
            
            for bullet in self.bullets:
                bullet.draw(self.screen, camera_x, camera_y)
            
            self.ui.draw_hud(self.screen, self.ship, self.score, galaxy.name)
            
            self.ui._draw_minimap(self.screen, self.ship, galaxy)
        
        elif self.state == GameState.PAUSED:
            galaxy = self._get_current_galaxy()
            camera_x = self.ship.x - SCREEN_WIDTH // 2
            camera_y = self.ship.y - SCREEN_HEIGHT // 2
            
            for star in self.stars:
                star.draw(self.screen, camera_x, camera_y)
            
            self.ship.draw(self.screen, camera_x, camera_y)
            self.ui.draw_hud(self.screen, self.ship, self.score, galaxy.name)
            self.ui.draw_pause(self.screen)
        
        elif self.state == GameState.GAME_OVER:
            self.ui.draw_game_over(self.screen, self.score)
        
        elif self.state == GameState.VICTORY:
            self.ui.draw_victory(self.screen, self.score)
        
        elif self.state == GameState.WARP:
            next_galaxy = self.galaxies[self.current_galaxy_index + 1].name if self.current_galaxy_index + 1 < len(self.galaxies) else "Unknown Frontier"
            self.ui.draw_warp(self.screen, self.warp_progress, next_galaxy)
        
        pygame.display.flip()
    
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            
            if event.type == pygame.KEYDOWN:
                if self.state == GameState.MENU:
                    if event.key == pygame.K_SPACE:
                        self._start_new_game()
                
                elif self.state == GameState.PLAYING:
                    if event.key == pygame.K_ESCAPE:
                        self.state = GameState.PAUSED
                    elif event.key == pygame.K_e:
                        galaxy = self._get_current_galaxy()
                        if galaxy.boss_defeated and self.ship.total_resources >= 1000:
                            self.state = GameState.WARP
                            self.warp_progress = 0.0
                            self.warp_timer = 0.0
                
                elif self.state == GameState.PAUSED:
                    if event.key == pygame.K_ESCAPE:
                        self.state = GameState.PLAYING
                
                elif self.state == GameState.GAME_OVER or self.state == GameState.VICTORY:
                    if event.key == pygame.K_r:
                        self._start_new_game()
                    elif event.key == pygame.K_ESCAPE:
                        self.state = GameState.MENU
        
        return True
    
    def run(self):
        running = True
        while running:
            dt = self.clock.tick(FPS) / 1000.0
            
            running = self.handle_events()
            self.update(dt)
            self.draw()
        
        pygame.quit()

if __name__ == "__main__":
    game = Game()
    game.run()
