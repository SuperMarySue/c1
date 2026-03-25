import pygame
import random
import math
from enum import Enum

# Initialize Pygame
pygame.init()

# Constants
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 800
FPS = 60

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
CYAN = (0, 255, 255)
ORANGE = (255, 165, 0)
PURPLE = (128, 0, 128)

# Game States
class GameState(Enum):
    MENU = 1
    PLAYING = 2
    PAUSED = 3
    GAME_OVER = 4
    VICTORY = 5

# Ship States
class ShipState(Enum):
    NORMAL = 1
    ACCELERATING = 2
    DECELERATING = 3
    TURNING = 4
    ATTACKING = 5

# Enemy States
class EnemyState(Enum):
    PATROLLING = 1
    CHASING = 2
    ATTACKING = 3
    FLEEING = 4

# Resource Types
class ResourceType(Enum):
    ORE = 1
    FUEL = 2
    ENERGY = 3

class Ship:
    def __init__(self):
        self.x = SCREEN_WIDTH // 2
        self.y = SCREEN_HEIGHT // 2
        self.width = 40
        self.height = 50
        self.speed = 5
        self.max_speed = 8
        self.min_speed = 1.5
        self.angle = -90
        self.health = 100
        self.max_health = 100
        self.shield = 50
        self.max_shield = 50
        self.fuel = 100
        self.max_fuel = 100
        self.state = ShipState.NORMAL
        self.velocity_x = 0
        self.velocity_y = 0
        self.weapon_damage = 10
        self.weapon_cooldown = 0
        self.score = 0
        self.resources = {
            'ore': 0,
            'fuel': 0,
            'energy': 0
        }
        self.total_resources = 0
        self.current_galaxy = 1
        self.bosses_defeated = 0

    def update(self, keys):
        # Handle movement
        if keys[pygame.K_LSHIFT] and self.fuel > 0:
            self.state = ShipState.ACCELERATING
            current_speed = self.speed * 1.5
            self.fuel -= 0.2
        elif keys[pygame.K_LCTRL]:
            self.state = ShipState.DECELERATING
            current_speed = self.speed * 0.3
        else:
            self.state = ShipState.NORMAL
            current_speed = self.speed

        # Movement
        dx = 0
        dy = 0
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            dy = -current_speed
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            dy = current_speed
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            dx = -current_speed
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            dx = current_speed

        # Apply movement with smooth deceleration
        self.velocity_x = self.velocity_x * 0.9 + dx * 0.1
        self.velocity_y = self.velocity_y * 0.9 + dy * 0.1

        self.x += self.velocity_x
        self.y += self.velocity_y

        # Boundary check
        self.x = max(self.width // 2, min(SCREEN_WIDTH - self.width // 2, self.x))
        self.y = max(self.height // 2, min(SCREEN_HEIGHT - self.height // 2, self.y))

        # Update angle based on movement
        if dx != 0 or dy != 0:
            self.angle = math.degrees(math.atan2(dy, dx))

        # Regen fuel slowly
        if self.state != ShipState.ACCELERATING and self.fuel < self.max_fuel:
            self.fuel += 0.05

        # Regen shield
        if self.shield < self.max_shield:
            self.shield += 0.02

        # Cooldown
        if self.weapon_cooldown > 0:
            self.weapon_cooldown -= 1

    def draw(self, screen):
        # Draw ship as a triangle
        points = []
        for angle_offset in [0, 140, 220]:
            rad = math.radians(self.angle + angle_offset)
            px = self.x + math.cos(rad) * self.width // 2
            py = self.y + math.sin(rad) * self.height // 2
            points.append((px, py))
        pygame.draw.polygon(screen, CYAN, points)
        
        # Draw engine flame when accelerating
        if self.state == ShipState.ACCELERATING:
            flame_x = self.x - math.cos(math.radians(self.angle)) * 25
            flame_y = self.y - math.sin(math.radians(self.angle)) * 25
            pygame.draw.circle(screen, ORANGE, (int(flame_x), int(flame_y)), 8)

    def shoot(self):
        if self.weapon_cooldown <= 0 and self.fuel >= 2:
            self.fuel -= 2
            self.weapon_cooldown = 15
            rad = math.radians(self.angle)
            return Bullet(
                self.x + math.cos(rad) * 30,
                self.y + math.sin(rad) * 30,
                self.angle,
                self.weapon_damage,
                True
            )
        return None

    def take_damage(self, damage):
        if self.shield > 0:
            shield_damage = min(damage, self.shield)
            self.shield -= shield_damage
            damage -= shield_damage
        self.health -= damage
        if self.health <= 0:
            self.health = 0
            return True
        return False

class Bullet:
    def __init__(self, x, y, angle, damage, is_player):
        self.x = x
        self.y = y
        self.angle = angle
        self.speed = 12
        self.damage = damage
        self.is_player = is_player
        self.radius = 4 if is_player else 6

    def update(self):
        rad = math.radians(self.angle)
        self.x += math.cos(rad) * self.speed
        self.y += math.sin(rad) * self.speed

    def draw(self, screen):
        color = YELLOW if self.is_player else RED
        pygame.draw.circle(screen, color, (int(self.x), int(self.y)), self.radius)

    def is_off_screen(self):
        return (self.x < 0 or self.x > SCREEN_WIDTH or
                self.y < 0 or self.y > SCREEN_HEIGHT)

class Enemy:
    def __init__(self, x, y, enemy_type):
        self.x = x
        self.y = y
        self.type = enemy_type
        self.state = EnemyState.PATROLLING
        self.patrol_angle = random.random() * math.pi * 2
        self.patrol_radius = 100
        self.patrol_center = (x, y)
        
        if enemy_type == 'small':
            self.width = 20
            self.height = 25
            self.speed = 4
            self.health = 20
            self.max_health = 20
            self.damage = 5
            self.color = RED
            self.shoot_cooldown = 0
            self.score_value = 50
        elif enemy_type == 'medium':
            self.width = 35
            self.height = 40
            self.speed = 2.5
            self.health = 50
            self.max_health = 50
            self.damage = 10
            self.color = PURPLE
            self.shoot_cooldown = 0
            self.score_value = 100
        elif enemy_type == 'boss':
            self.width = 80
            self.height = 90
            self.speed = 1.5
            self.health = 300
            self.max_health = 300
            self.damage = 20
            self.color = ORANGE
            self.shoot_cooldown = 0
            self.attack_pattern = 0
            self.score_value = 500

    def update(self, player_x, player_y):
        dx = player_x - self.x
        dy = player_y - self.y
        distance = math.hypot(dx, dy)
        self.angle = math.degrees(math.atan2(dy, dx))

        # State machine
        if self.health < self.max_health * 0.3 and distance < 400:
            self.state = EnemyState.FLEEING
        elif distance < 300:
            self.state = EnemyState.ATTACKING
        elif distance < 500:
            self.state = EnemyState.CHASING
        else:
            self.state = EnemyState.PATROLLING

        if self.state == EnemyState.PATROLLING:
            self.patrol_angle += 0.02
            self.x = self.patrol_center[0] + math.cos(self.patrol_angle) * self.patrol_radius
            self.y = self.patrol_center[1] + math.sin(self.patrol_angle) * self.patrol_radius
        elif self.state == EnemyState.CHASING:
            self.x += (dx / distance) * self.speed
            self.y += (dy / distance) * self.speed
        elif self.state == EnemyState.ATTACKING:
            if distance > 150:
                self.x += (dx / distance) * self.speed * 0.5
                self.y += (dy / distance) * self.speed * 0.5
            if self.shoot_cooldown <= 0:
                self.shoot_cooldown = 60 if self.type != 'boss' else 30
                return self.shoot()
        elif self.state == EnemyState.FLEEING:
            self.x -= (dx / distance) * self.speed * 1.5
            self.y -= (dy / distance) * self.speed * 1.5

        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1

        # Boundary check
        self.x = max(self.width // 2, min(SCREEN_WIDTH - self.width // 2, self.x))
        self.y = max(self.height // 2, min(SCREEN_HEIGHT - self.height // 2, self.y))
        return None

    def shoot(self):
        bullets = []
        if self.type == 'boss':
            # Boss shoots multiple bullets in different patterns
            self.attack_pattern = (self.attack_pattern + 1) % 3
            if self.attack_pattern == 0:
                # Spread shot
                for offset in [-30, 0, 30]:
                    bullets.append(Bullet(self.x, self.y, self.angle + offset, self.damage, False))
            elif self.attack_pattern == 1:
                # Circular shot
                for i in range(8):
                    bullets.append(Bullet(self.x, self.y, i * 45, self.damage // 2, False))
            else:
                # Targeted shot
                bullets.append(Bullet(self.x, self.y, self.angle, self.damage * 1.5, False))
        else:
            bullets.append(Bullet(self.x, self.y, self.angle, self.damage, False))
        return bullets

    def draw(self, screen):
        # Draw enemy as a diamond shape
        points = []
        for angle_offset in [0, 90, 180, 270]:
            rad = math.radians(self.angle + angle_offset)
            px = self.x + math.cos(rad) * self.width // 2
            py = self.y + math.sin(rad) * self.height // 2
            points.append((px, py))
        pygame.draw.polygon(screen, self.color, points)

        # Draw health bar
        bar_width = self.width
        bar_height = 4
        bar_x = self.x - bar_width // 2
        bar_y = self.y - self.height // 2 - 10
        health_percent = self.health / self.max_health
        pygame.draw.rect(screen, RED, (bar_x, bar_y, bar_width, bar_height))
        pygame.draw.rect(screen, GREEN, (bar_x, bar_y, bar_width * health_percent, bar_height))

    def take_damage(self, damage):
        self.health -= damage
        if self.health <= 0:
            return True
        return False

class Resource:
    def __init__(self, x, y, resource_type):
        self.x = x
        self.y = y
        self.type = resource_type
        self.radius = 12
        self.collected = False
        
        if resource_type == ResourceType.ORE:
            self.color = (139, 69, 19)  # Brown
            self.value = 10
        elif resource_type == ResourceType.FUEL:
            self.color = (0, 191, 255)  # Deep sky blue
            self.value = 15
        else:  # ENERGY
            self.color = (255, 255, 0)  # Yellow
            self.value = 20

    def draw(self, screen):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)
        # Draw inner circle for visual effect
        pygame.draw.circle(screen, WHITE, (int(self.x), int(self.y)), self.radius // 2)

class Asteroid:
    def __init__(self):
        self.x = random.randint(0, SCREEN_WIDTH)
        self.y = random.randint(0, SCREEN_HEIGHT)
        self.radius = random.randint(15, 35)
        self.health = self.radius * 2
        self.color = (100, 100, 100)
        self.velocity_x = random.uniform(-1, 1)
        self.velocity_y = random.uniform(-1, 1)

    def update(self):
        self.x += self.velocity_x
        self.y += self.velocity_y
        
        # Wrap around screen
        if self.x < -self.radius:
            self.x = SCREEN_WIDTH + self.radius
        if self.x > SCREEN_WIDTH + self.radius:
            self.x = -self.radius
        if self.y < -self.radius:
            self.y = SCREEN_HEIGHT + self.radius
        if self.y > SCREEN_HEIGHT + self.radius:
            self.y = -self.radius

    def draw(self, screen):
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)
        # Add some craters
        for i in range(3):
            crater_x = self.x + random.randint(-self.radius//2, self.radius//2)
            crater_y = self.y + random.randint(-self.radius//2, self.radius//2)
            crater_r = random.randint(3, 6)
            pygame.draw.circle(screen, (70, 70, 70), (int(crater_x), int(crater_y)), crater_r)

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Space Explorer - Unknown Frontier")
        self.clock = pygame.time.Clock()
        self.state = GameState.MENU
        self.ship = Ship()
        self.bullets = []
        self.enemies = []
        self.resources = []
        self.asteroids = []
        self.font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)
        self.galaxy_resources_needed = [300, 600, 1000]
        self.spawn_timer = 0
        self.resource_timer = 0
        self.warp_effect = 0
        self.transitioning = False

        # Initialize asteroids
        for _ in range(15):
            self.asteroids.append(Asteroid())

    def spawn_enemy(self):
        x = random.choice([0, SCREEN_WIDTH])
        y = random.randint(0, SCREEN_HEIGHT)
        if x == 0:
            x = -50
        else:
            x = SCREEN_WIDTH + 50

        # Spawn based on galaxy level
        if self.ship.current_galaxy == 1:
            enemy_type = random.choice(['small', 'small', 'medium'])
        elif self.ship.current_galaxy == 2:
            enemy_type = random.choice(['small', 'medium', 'medium'])
        else:
            enemy_type = random.choice(['medium', 'medium', 'boss'])

        self.enemies.append(Enemy(x, y, enemy_type))

    def spawn_resource(self):
        x = random.randint(50, SCREEN_WIDTH - 50)
        y = random.randint(50, SCREEN_HEIGHT - 50)
        resource_type = random.choice(list(ResourceType))
        self.resources.append(Resource(x, y, resource_type))

    def check_collision(self, obj1, obj2, radius1, radius2):
        dx = obj1.x - obj2.x
        dy = obj1.y - obj2.y
        distance = math.hypot(dx, dy)
        return distance < radius1 + radius2

    def handle_collisions(self):
        # Player bullets hitting enemies
        for bullet in self.bullets[:]:
            if bullet.is_player:
                for enemy in self.enemies[:]:
                    if self.check_collision(bullet, enemy, bullet.radius, enemy.width // 2):
                        if enemy.take_damage(bullet.damage):
                            self.ship.score += enemy.score_value
                            # Drop resource when enemy dies
                            if random.random() < 0.5:
                                resource_type = random.choice(list(ResourceType))
                                self.resources.append(Resource(enemy.x, enemy.y, resource_type))
                            if enemy.type == 'boss':
                                self.ship.bosses_defeated += 1
                            self.enemies.remove(enemy)
                        if bullet in self.bullets:
                            self.bullets.remove(bullet)
                        break
            else:
                # Enemy bullets hitting player
                if self.check_collision(bullet, self.ship, bullet.radius, self.ship.width // 2):
                    if self.ship.take_damage(bullet.damage):
                        self.state = GameState.GAME_OVER
                    if bullet in self.bullets:
                        self.bullets.remove(bullet)

        # Enemy collision with player
        for enemy in self.enemies:
            if self.check_collision(enemy, self.ship, enemy.width // 2, self.ship.width // 2):
                if self.ship.take_damage(enemy.damage // 2):
                    self.state = GameState.GAME_OVER
                # Push player back
                dx = self.ship.x - enemy.x
                dy = self.ship.y - enemy.y
                dist = math.hypot(dx, dy)
                if dist > 0:
                    self.ship.velocity_x += (dx / dist) * 5
                    self.ship.velocity_y += (dy / dist) * 5

        # Asteroid collisions
        for asteroid in self.asteroids:
            if self.check_collision(asteroid, self.ship, asteroid.radius, self.ship.width // 2):
                if self.ship.take_damage(10):
                    self.state = GameState.GAME_OVER
                # Push player back
                dx = self.ship.x - asteroid.x
                dy = self.ship.y - asteroid.y
                dist = math.hypot(dx, dy)
                if dist > 0:
                    self.ship.velocity_x += (dx / dist) * 3
                    self.ship.velocity_y += (dy / dist) * 3

        # Resource collection
        for resource in self.resources[:]:
            if self.check_collision(resource, self.ship, resource.radius, self.ship.width // 2):
                if resource.type == ResourceType.ORE:
                    self.ship.resources['ore'] += resource.value
                    self.ship.total_resources += resource.value
                elif resource.type == ResourceType.FUEL:
                    self.ship.resources['fuel'] += resource.value
                    self.ship.total_resources += resource.value
                    self.ship.fuel = min(self.ship.max_fuel, self.ship.fuel + 20)
                else:  # ENERGY
                    self.ship.resources['energy'] += resource.value
                    self.ship.total_resources += resource.value
                    self.ship.shield = min(self.ship.max_shield, self.ship.shield + 15)
                self.ship.score += resource.value
                self.resources.remove(resource)

    def draw_ui(self):
        # Top bar - Score and resources
        score_text = self.font.render(f"Score: {self.ship.score}", True, WHITE)
        self.screen.blit(score_text, (20, 10))

        resource_text = self.font.render(f"Resources: {self.ship.total_resources}/1000", True, WHITE)
        self.screen.blit(resource_text, (SCREEN_WIDTH // 2 - 100, 10))

        galaxy_text = self.font.render(f"Galaxy {self.ship.current_galaxy}/3", True, WHITE)
        self.screen.blit(galaxy_text, (SCREEN_WIDTH - 150, 10))

        # Left side - Health and Shield
        # Health bar
        pygame.draw.rect(self.screen, RED, (20, 60, 200, 20))
        health_percent = self.ship.health / self.ship.max_health
        pygame.draw.rect(self.screen, GREEN, (20, 60, 200 * health_percent, 20))
        health_text = self.small_font.render(f"Health: {int(self.ship.health)}", True, WHITE)
        self.screen.blit(health_text, (20, 85))

        # Shield bar
        pygame.draw.rect(self.screen, (50, 50, 50), (20, 110, 200, 20))
        shield_percent = self.ship.shield / self.ship.max_shield
        pygame.draw.rect(self.screen, CYAN, (20, 110, 200 * shield_percent, 20))
        shield_text = self.small_font.render(f"Shield: {int(self.ship.shield)}", True, WHITE)
        self.screen.blit(shield_text, (20, 135))

        # Fuel bar
        pygame.draw.rect(self.screen, (50, 50, 50), (20, 160, 200, 20))
        fuel_percent = self.ship.fuel / self.ship.max_fuel
        pygame.draw.rect(self.screen, BLUE, (20, 160, 200 * fuel_percent, 20))
        fuel_text = self.small_font.render(f"Fuel: {int(self.ship.fuel)}", True, WHITE)
        self.screen.blit(fuel_text, (20, 185))

        # Resource counts
        ore_text = self.small_font.render(f"Ore: {self.ship.resources['ore']}", True, (139, 69, 19))
        self.screen.blit(ore_text, (20, 210))
        fuel_res_text = self.small_font.render(f"Fuel Res: {self.ship.resources['fuel']}", True, (0, 191, 255))
        self.screen.blit(fuel_res_text, (20, 235))
        energy_text = self.small_font.render(f"Energy: {self.ship.resources['energy']}", True, YELLOW)
        self.screen.blit(energy_text, (20, 260))

        # Right side - Minimap
        minimap_size = 150
        minimap_x = SCREEN_WIDTH - minimap_size - 20
        minimap_y = 60
        pygame.draw.rect(self.screen, (20, 20, 40), (minimap_x, minimap_y, minimap_size, minimap_size))
        pygame.draw.rect(self.screen, WHITE, (minimap_x, minimap_y, minimap_size, minimap_size), 2)

        # Draw player on minimap
        player_map_x = minimap_x + (self.ship.x / SCREEN_WIDTH) * minimap_size
        player_map_y = minimap_y + (self.ship.y / SCREEN_HEIGHT) * minimap_size
        pygame.draw.circle(self.screen, CYAN, (int(player_map_x), int(player_map_y)), 4)

        # Draw enemies on minimap
        for enemy in self.enemies:
            enemy_map_x = minimap_x + (enemy.x / SCREEN_WIDTH) * minimap_size
            enemy_map_y = minimap_y + (enemy.y / SCREEN_HEIGHT) * minimap_size
            if 0 <= enemy_map_x <= minimap_size and 0 <= enemy_map_y <= minimap_size:
                pygame.draw.circle(self.screen, RED, (int(enemy_map_x), int(enemy_map_y)), 3 if enemy.type != 'boss' else 5)

        # Draw resources on minimap
        for resource in self.resources:
            res_map_x = minimap_x + (resource.x / SCREEN_WIDTH) * minimap_size
            res_map_y = minimap_y + (resource.y / SCREEN_HEIGHT) * minimap_size
            if 0 <= res_map_x <= minimap_size and 0 <= res_map_y <= minimap_size:
                pygame.draw.circle(self.screen, resource.color, (int(res_map_x), int(res_map_y)), 2)

        # Bottom - Weapon info
        weapon_text = self.small_font.render("Weapon: Laser (SPACE)", True, WHITE)
        self.screen.blit(weapon_text, (SCREEN_WIDTH // 2 - 80, SCREEN_HEIGHT - 40))

        # Controls hint
        controls_text = self.small_font.render("WASD: Move | SHIFT: Boost | CTRL: Brake | SPACE: Shoot | P: Pause", True, WHITE)
        self.screen.blit(controls_text, (SCREEN_WIDTH // 2 - 250, SCREEN_HEIGHT - 20))

    def draw_menu(self):
        self.screen.fill(BLACK)
        title = self.font.render("SPACE EXPLORER", True, CYAN)
        subtitle = self.small_font.render("Journey to the Unknown Frontier", True, WHITE)
        start_text = self.small_font.render("Press ENTER to Start", True, YELLOW)
        
        self.screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, SCREEN_HEIGHT // 3))
        self.screen.blit(subtitle, (SCREEN_WIDTH // 2 - subtitle.get_width() // 2, SCREEN_HEIGHT // 3 + 50))
        self.screen.blit(start_text, (SCREEN_WIDTH // 2 - start_text.get_width() // 2, SCREEN_HEIGHT // 2))

        # Draw some stars
        for _ in range(50):
            x = random.randint(0, SCREEN_WIDTH)
            y = random.randint(0, SCREEN_HEIGHT)
            pygame.draw.circle(self.screen, WHITE, (x, y), 1)

    def draw_pause(self):
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.set_alpha(128)
        overlay.fill(BLACK)
        self.screen.blit(overlay, (0, 0))
        
        pause_text = self.font.render("PAUSED", True, WHITE)
        resume_text = self.small_font.render("Press P to Resume", True, YELLOW)
        
        self.screen.blit(pause_text, (SCREEN_WIDTH // 2 - pause_text.get_width() // 2, SCREEN_HEIGHT // 2 - 30))
        self.screen.blit(resume_text, (SCREEN_WIDTH // 2 - resume_text.get_width() // 2, SCREEN_HEIGHT // 2 + 20))

    def draw_game_over(self):
        self.screen.fill(BLACK)
        game_over_text = self.font.render("GAME OVER", True, RED)
        score_text = self.small_font.render(f"Final Score: {self.ship.score}", True, WHITE)
        restart_text = self.small_font.render("Press ENTER to Restart", True, YELLOW)
        
        self.screen.blit(game_over_text, (SCREEN_WIDTH // 2 - game_over_text.get_width() // 2, SCREEN_HEIGHT // 3))
        self.screen.blit(score_text, (SCREEN_WIDTH // 2 - score_text.get_width() // 2, SCREEN_HEIGHT // 3 + 50))
        self.screen.blit(restart_text, (SCREEN_WIDTH // 2 - restart_text.get_width() // 2, SCREEN_HEIGHT // 2))

    def draw_victory(self):
        self.screen.fill(BLACK)
        victory_text = self.font.render("VICTORY!", True, GREEN)
        subtitle = self.small_font.render("You reached the Unknown Frontier!", True, WHITE)
        score_text = self.small_font.render(f"Final Score: {self.ship.score}", True, WHITE)
        restart_text = self.small_font.render("Press ENTER to Play Again", True, YELLOW)
        
        self.screen.blit(victory_text, (SCREEN_WIDTH // 2 - victory_text.get_width() // 2, SCREEN_HEIGHT // 3))
        self.screen.blit(subtitle, (SCREEN_WIDTH // 2 - subtitle.get_width() // 2, SCREEN_HEIGHT // 3 + 50))
        self.screen.blit(score_text, (SCREEN_WIDTH // 2 - score_text.get_width() // 2, SCREEN_HEIGHT // 3 + 100))
        self.screen.blit(restart_text, (SCREEN_WIDTH // 2 - restart_text.get_width() // 2, SCREEN_HEIGHT // 2))

    def draw_warp_effect(self):
        if self.warp_effect > 0:
            alpha = int((self.warp_effect / 60) * 255)
            warp_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            warp_surface.set_alpha(alpha)
            warp_surface.fill(CYAN)
            self.screen.blit(warp_surface, (0, 0))
            self.warp_effect -= 1

            # Draw warp lines
            for i in range(20):
                x = SCREEN_WIDTH // 2 + random.randint(-100, 100)
                y = SCREEN_HEIGHT // 2 + random.randint(-100, 100)
                length = random.randint(50, 200)
                angle = random.random() * math.pi * 2
                end_x = x + math.cos(angle) * length
                end_y = y + math.sin(angle) * length
                pygame.draw.line(self.screen, WHITE, (x, y), (int(end_x), int(end_y)), 2)

    def transition_galaxy(self):
        if self.ship.current_galaxy < 3 and self.ship.total_resources >= self.galaxy_resources_needed[self.ship.current_galaxy - 1]:
            self.ship.current_galaxy += 1
            self.warp_effect = 60
            self.transitioning = True
            # Clear enemies for new galaxy
            self.enemies = []
            self.resources = []
            return True
        elif self.ship.current_galaxy == 3 and self.ship.total_resources >= 1000 and self.ship.bosses_defeated >= 3:
            self.state = GameState.VICTORY
        return False

    def reset_game(self):
        self.ship = Ship()
        self.bullets = []
        self.enemies = []
        self.resources = []
        self.asteroids = []
        self.spawn_timer = 0
        self.resource_timer = 0
        self.warp_effect = 0
        self.transitioning = False
        
        # Reinitialize asteroids
        for _ in range(15):
            self.asteroids.append(Asteroid())

    def run(self):
        running = True
        while running:
            self.screen.fill((0, 0, 20))  # Dark blue space background

            # Draw stars
            for _ in range(30):
                x = random.randint(0, SCREEN_WIDTH)
                y = random.randint(0, SCREEN_HEIGHT)
                pygame.draw.circle(self.screen, WHITE, (x, y), 1)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    if event.key == pygame.K_RETURN:
                        if self.state == GameState.MENU:
                            self.state = GameState.PLAYING
                        elif self.state == GameState.GAME_OVER or self.state == GameState.VICTORY:
                            self.reset_game()
                            self.state = GameState.PLAYING
                    if event.key == pygame.K_p and self.state == GameState.PLAYING:
                        self.state = GameState.PAUSED
                    elif event.key == pygame.K_p and self.state == GameState.PAUSED:
                        self.state = GameState.PLAYING

            keys = pygame.key.get_pressed()

            if self.state == GameState.MENU:
                self.draw_menu()
            elif self.state == GameState.PLAYING:
                # Update ship
                self.ship.update(keys)

                # Shooting
                if keys[pygame.K_SPACE]:
                    bullet = self.ship.shoot()
                    if bullet:
                        self.bullets.append(bullet)

                # Spawn enemies
                self.spawn_timer += 1
                if self.spawn_timer >= 120 and len(self.enemies) < 8:
                    self.spawn_enemy()
                    self.spawn_timer = 0

                # Spawn resources
                self.resource_timer += 1
                if self.resource_timer >= 180 and len(self.resources) < 10:
                    self.spawn_resource()
                    self.resource_timer = 0

                # Update bullets
                for bullet in self.bullets[:]:
                    bullet.update()
                    if bullet.is_off_screen():
                        self.bullets.remove(bullet)

                # Update enemies
                for enemy in self.enemies:
                    enemy_bullets = enemy.update(self.ship.x, self.ship.y)
                    if enemy_bullets:
                        self.bullets.extend(enemy_bullets)

                # Update asteroids
                for asteroid in self.asteroids:
                    asteroid.update()

                # Check collisions
                self.handle_collisions()

                # Check for galaxy transition
                if not self.transitioning:
                    self.transition_galaxy()
                elif self.warp_effect <= 0:
                    self.transitioning = False

                # Draw everything
                for asteroid in self.asteroids:
                    asteroid.draw(self.screen)

                for resource in self.resources:
                    resource.draw(self.screen)

                for enemy in self.enemies:
                    enemy.draw(self.screen)

                for bullet in self.bullets:
                    bullet.draw(self.screen)

                self.ship.draw(self.screen)

                # Draw UI
                self.draw_ui()

                # Draw warp effect
                self.draw_warp_effect()

            elif self.state == GameState.PAUSED:
                # Draw game state first
                for asteroid in self.asteroids:
                    asteroid.draw(self.screen)
                for resource in self.resources:
                    resource.draw(self.screen)
                for enemy in self.enemies:
                    enemy.draw(self.screen)
                for bullet in self.bullets:
                    bullet.draw(self.screen)
                self.ship.draw(self.screen)
                self.draw_ui()
                self.draw_pause()
            elif self.state == GameState.GAME_OVER:
                self.draw_game_over()
            elif self.state == GameState.VICTORY:
                self.draw_victory()

            pygame.display.flip()
            self.clock.tick(FPS)

        pygame.quit()

if __name__ == "__main__":
    game = Game()
    game.run()
