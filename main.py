import pygame
import sys
import math
import random
from enum import Enum, auto
from dataclasses import dataclass
from typing import List, Optional, Tuple

pygame.init()

SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
CYAN = (0, 255, 255)
MAGENTA = (255, 0, 255)
ORANGE = (255, 165, 0)
GRAY = (128, 128, 128)
DARK_GRAY = (64, 64, 64)
LIGHT_GRAY = (192, 192, 192)

class GameState(Enum):
    MENU = auto()
    PLAYING = auto()
    PAUSED = auto()
    GAME_OVER = auto()
    VICTORY = auto()
    WARP = auto()

class ShipState(Enum):
    NORMAL = auto()
    BOOST = auto()
    BRAKE = auto()
    TURNING = auto()
    ATTACKING = auto()

class EnemyState(Enum):
    PATROL = auto()
    CHASE = auto()
    ATTACK = auto()
    FLEE = auto()

class EnemyType(Enum):
    SCOUT = auto()
    FIGHTER = auto()
    BOSS = auto()

class ResourceType(Enum):
    MINERAL = auto()
    FUEL = auto()
    ENERGY = auto()

@dataclass
class Vector2:
    x: float
    y: float
    
    def __add__(self, other):
        return Vector2(self.x + other.x, self.y + other.y)
    
    def __sub__(self, other):
        return Vector2(self.x - other.x, self.y - other.y)
    
    def __mul__(self, scalar):
        return Vector2(self.x * scalar, self.y * scalar)
    
    def length(self):
        return math.sqrt(self.x ** 2 + self.y ** 2)
    
    def normalize(self):
        length = self.length()
        if length > 0:
            return Vector2(self.x / length, self.y / length)
        return Vector2(0, 0)
    
    def distance_to(self, other):
        return math.sqrt((self.x - other.x) ** 2 + (self.y - other.y) ** 2)

def get_font(size):
    # 尝试使用支持中文的字体
    chinese_fonts = [
        'simhei',  # 黑体
        'simsun',  # 宋体
        'microsoftyahei',  # 微软雅黑
        'nsimsun',
        'dengxian',
    ]
    
    for font_name in chinese_fonts:
        try:
            font = pygame.font.SysFont(font_name, size)
            # 测试是否能渲染中文
            test_surface = font.render('测试', True, WHITE)
            if test_surface.get_width() > 10:
                return font
        except:
            continue
    
    # 如果都找不到，返回默认字体
    return pygame.font.SysFont(None, size)

def draw_text(surface, text, size, x, y, color=WHITE, center=True):
    font = get_font(size)
    text_surface = font.render(text, True, color)
    text_rect = text_surface.get_rect()
    if center:
        text_rect.center = (x, y)
    else:
        text_rect.topleft = (x, y)
    surface.blit(text_surface, text_rect)

def draw_bar(surface, x, y, width, height, current, maximum, color, bg_color=DARK_GRAY):
    ratio = current / maximum if maximum > 0 else 0
    fill_width = int(width * ratio)
    pygame.draw.rect(surface, bg_color, (x, y, width, height))
    pygame.draw.rect(surface, color, (x, y, fill_width, height))
    pygame.draw.rect(surface, WHITE, (x, y, width, height), 2)

class Camera:
    def __init__(self, width, height):
        self.x = 0
        self.y = 0
        self.width = width
        self.height = height
    
    def follow(self, target_x, target_y):
        self.x = target_x - self.width // 2
        self.y = target_y - self.height // 2
    
    def world_to_screen(self, world_x, world_y):
        return int(world_x - self.x), int(world_y - self.y)
    
    def screen_to_world(self, screen_x, screen_y):
        return screen_x + self.x, screen_y + self.y

class Particle:
    def __init__(self, x, y, vx, vy, lifetime, color, size=3):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.color = color
        self.size = size
    
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.lifetime -= 1
        return self.lifetime > 0
    
    def draw(self, surface, camera):
        screen_x, screen_y = camera.world_to_screen(self.x, self.y)
        alpha = self.lifetime / self.max_lifetime
        color = tuple(int(c * alpha) for c in self.color)
        pygame.draw.circle(surface, color, (int(screen_x), int(screen_y)), int(self.size * alpha))

class Bullet:
    def __init__(self, x, y, angle, speed, damage, is_player=True):
        self.x = x
        self.y = y
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.damage = damage
        self.is_player = is_player
        self.lifetime = 120
        self.radius = 4
    
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.lifetime -= 1
        return self.lifetime > 0
    
    def get_rect(self):
        return pygame.Rect(self.x - self.radius, self.y - self.radius, 
                          self.radius * 2, self.radius * 2)
    
    def draw(self, surface, camera):
        screen_x, screen_y = camera.world_to_screen(self.x, self.y)
        color = CYAN if self.is_player else RED
        pygame.draw.circle(surface, color, (int(screen_x), int(screen_y)), self.radius)

class Resource:
    def __init__(self, x, y, resource_type):
        self.x = x
        self.y = y
        self.type = resource_type
        self.radius = 12
        self.collected = False
        self.value = random.randint(10, 30)
        
        self.colors = {
            ResourceType.MINERAL: (139, 69, 19),
            ResourceType.FUEL: ORANGE,
            ResourceType.ENERGY: CYAN
        }
    
    def get_rect(self):
        return pygame.Rect(self.x - self.radius, self.y - self.radius,
                          self.radius * 2, self.radius * 2)
    
    def draw(self, surface, camera):
        if self.collected:
            return
        screen_x, screen_y = camera.world_to_screen(self.x, self.y)
        color = self.colors[self.type]
        pygame.draw.circle(surface, color, (int(screen_x), int(screen_y)), self.radius)
        pygame.draw.circle(surface, WHITE, (int(screen_x), int(screen_y)), self.radius, 2)
        
        # 绘制图标
        if self.type == ResourceType.MINERAL:
            pygame.draw.rect(surface, WHITE, (screen_x - 4, screen_y - 4, 8, 8))
        elif self.type == ResourceType.FUEL:
            pygame.draw.polygon(surface, WHITE, [
                (screen_x, screen_y - 5),
                (screen_x + 4, screen_y + 3),
                (screen_x - 4, screen_y + 3)
            ])
        else:
            pygame.draw.circle(surface, WHITE, (screen_x, screen_y), 4)

class Asteroid:
    def __init__(self, x, y, size):
        self.x = x
        self.y = y
        self.size = size
        self.radius = size * 15
        self.angle = random.uniform(0, math.pi * 2)
        self.rotation_speed = random.uniform(-0.02, 0.02)
        self.vx = random.uniform(-0.5, 0.5)
        self.vy = random.uniform(-0.5, 0.5)
        
        # 生成不规则形状
        self.points = []
        num_points = random.randint(6, 10)
        for i in range(num_points):
            angle = (i / num_points) * math.pi * 2
            r = self.radius * random.uniform(0.7, 1.0)
            px = math.cos(angle) * r
            py = math.sin(angle) * r
            self.points.append((px, py))
    
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.angle += self.rotation_speed
    
    def get_rect(self):
        return pygame.Rect(self.x - self.radius, self.y - self.radius,
                          self.radius * 2, self.radius * 2)
    
    def draw(self, surface, camera):
        screen_x, screen_y = camera.world_to_screen(self.x, self.y)
        rotated_points = []
        for px, py in self.points:
            cos_a = math.cos(self.angle)
            sin_a = math.sin(self.angle)
            rx = px * cos_a - py * sin_a
            ry = px * sin_a + py * cos_a
            rotated_points.append((screen_x + rx, screen_y + ry))
        
        pygame.draw.polygon(surface, GRAY, rotated_points)
        pygame.draw.polygon(surface, LIGHT_GRAY, rotated_points, 2)

class Ship:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.angle = -math.pi / 2
        self.vx = 0
        self.vy = 0
        
        # 基础属性
        self.max_health = 100
        self.health = self.max_health
        self.max_shield = 50
        self.shield = self.max_shield
        self.shield_regen = 0.1
        
        # 移动属性
        self.base_speed = 5
        self.boost_speed = 7.5
        self.brake_speed = 1.5
        self.acceleration = 0.3
        self.friction = 0.98
        self.rotation_speed = 0.08
        
        # 燃料系统
        self.max_fuel = 100
        self.fuel = self.max_fuel
        self.fuel_consumption = 0.3
        self.fuel_regen = 0.05
        
        # 武器系统
        self.weapon_damage = 10
        self.weapon_cooldown = 0
        self.weapon_max_cooldown = 15
        self.weapon_cost = 2
        
        # 状态
        self.state = ShipState.NORMAL
        self.radius = 15
        self.invincible = 0
        
        # 升级
        self.upgrades = {
            'speed': 1,
            'weapon': 1,
            'shield': 1
        }
    
    def update(self, keys):
        # 护盾回复
        if self.shield < self.max_shield:
            self.shield = min(self.max_shield, self.shield + self.shield_regen)
        
        # 燃料回复（缓慢）
        if self.fuel < self.max_fuel:
            self.fuel = min(self.max_fuel, self.fuel + self.fuel_regen)
        
        # 无敌时间
        if self.invincible > 0:
            self.invincible -= 1
        
        # 武器冷却
        if self.weapon_cooldown > 0:
            self.weapon_cooldown -= 1
        
        # 处理移动
        self._handle_movement(keys)
        
        # 应用摩擦力
        self.vx *= self.friction
        self.vy *= self.friction
        
        # 更新位置
        self.x += self.vx
        self.y += self.vy
    
    def _handle_movement(self, keys):
        # 转向 - 支持方向键和WASD
        turning = False
        
        # 左转向
        if keys[pygame.K_LEFT]:
            self.angle -= self.rotation_speed
            turning = True
        elif keys[pygame.K_a]:
            self.angle -= self.rotation_speed
            turning = True
            
        # 右转向
        if keys[pygame.K_RIGHT]:
            self.angle += self.rotation_speed
            turning = True
        elif keys[pygame.K_d]:
            self.angle += self.rotation_speed
            turning = True
        
        # 加速/减速
        speed = self.base_speed * self.upgrades['speed']
        
        # 检测Shift加速
        boosting = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
        braking = keys[pygame.K_LCTRL] or keys[pygame.K_RCTRL]
        
        if boosting and not braking:
            # 加速模式
            if self.fuel >= self.fuel_consumption:
                speed = self.boost_speed * self.upgrades['speed']
                self.fuel -= self.fuel_consumption
                self.state = ShipState.BOOST
        elif braking and not boosting:
            # 刹车模式
            self.vx *= 0.8
            self.vy *= 0.8
            self.state = ShipState.BRAKE
        else:
            self.state = ShipState.TURNING if turning else ShipState.NORMAL
        
        # 前进 - 支持方向键上或W
        moving_forward = False
        if keys[pygame.K_UP]:
            self.vx += math.cos(self.angle) * self.acceleration
            self.vy += math.sin(self.angle) * self.acceleration
            moving_forward = True
        elif keys[pygame.K_w]:
            self.vx += math.cos(self.angle) * self.acceleration
            self.vy += math.sin(self.angle) * self.acceleration
            moving_forward = True
        
        # 后退 - 支持下方向键或S
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self.vx -= math.cos(self.angle) * self.acceleration * 0.5
            self.vy -= math.sin(self.angle) * self.acceleration * 0.5
    
    def shoot(self):
        if self.weapon_cooldown <= 0 and self.fuel >= self.weapon_cost:
            self.weapon_cooldown = self.weapon_max_cooldown
            self.fuel -= self.weapon_cost
            self.state = ShipState.ATTACKING
            
            bullet_x = self.x + math.cos(self.angle) * 20
            bullet_y = self.y + math.sin(self.angle) * 20
            damage = self.weapon_damage * self.upgrades['weapon']
            return Bullet(bullet_x, bullet_y, self.angle, 12, damage, True)
        return None
    
    def take_damage(self, damage):
        if self.invincible > 0:
            return
        
        # 先扣护盾
        if self.shield > 0:
            shield_absorb = min(self.shield, damage)
            self.shield -= shield_absorb
            damage -= shield_absorb
        
        # 再扣生命值
        self.health -= damage
        self.invincible = 60  # 1秒无敌
        
        # 减速效果
        self.vx *= 0.5
        self.vy *= 0.5
    
    def heal(self, amount):
        self.health = min(self.max_health, self.health + amount)
    
    def add_fuel(self, amount):
        self.fuel = min(self.max_fuel, self.fuel + amount)
    
    def get_rect(self):
        return pygame.Rect(self.x - self.radius, self.y - self.radius,
                          self.radius * 2, self.radius * 2)
    
    def get_front_point(self):
        return (self.x + math.cos(self.angle) * self.radius,
                self.y + math.sin(self.angle) * self.radius)
    
    def draw(self, surface, camera):
        screen_x, screen_y = camera.world_to_screen(self.x, self.y)
        
        # 闪烁效果（无敌时）
        if self.invincible > 0 and self.invincible % 10 < 5:
            return
        
        # 绘制飞船（三角形）
        points = []
        for angle_offset in [0, 2.5, -2.5]:
            angle = self.angle + angle_offset
            if angle_offset == 0:
                r = self.radius
            else:
                r = self.radius * 0.6
            px = screen_x + math.cos(angle) * r
            py = screen_y + math.sin(angle) * r
            points.append((px, py))
        
        # 根据状态改变颜色
        if self.state == ShipState.BOOST:
            color = YELLOW
        elif self.state == ShipState.BRAKE:
            color = RED
        else:
            color = CYAN
        
        pygame.draw.polygon(surface, color, points)
        pygame.draw.polygon(surface, WHITE, points, 2)
        
        # 绘制引擎火焰
        if self.state == ShipState.BOOST or abs(self.vx) > 1 or abs(self.vy) > 1:
            flame_length = random.randint(10, 20)
            if self.state == ShipState.BOOST:
                flame_length = random.randint(20, 35)
            
            flame_x = screen_x - math.cos(self.angle) * flame_length
            flame_y = screen_y - math.sin(self.angle) * flame_length
            
            flame_color = ORANGE if self.state == ShipState.BOOST else RED
            pygame.draw.line(surface, flame_color, 
                           (screen_x - math.cos(self.angle) * self.radius * 0.5,
                            screen_y - math.sin(self.angle) * self.radius * 0.5),
                           (flame_x, flame_y), 4)

class Enemy:
    def __init__(self, x, y, enemy_type):
        self.x = x
        self.y = y
        self.type = enemy_type
        self.angle = random.uniform(0, math.pi * 2)
        self.state = EnemyState.PATROL
        
        # 根据类型设置属性
        if enemy_type == EnemyType.SCOUT:
            self.max_health = 30
            self.speed = 4
            self.damage = 5
            self.radius = 10
            self.detection_range = 250
            self.attack_range = 150
            self.flee_threshold = 0.3
            self.color = GREEN
        elif enemy_type == EnemyType.FIGHTER:
            self.max_health = 60
            self.speed = 3
            self.damage = 10
            self.radius = 15
            self.detection_range = 350
            self.attack_range = 250
            self.flee_threshold = 0.2
            self.color = ORANGE
            self.shoot_cooldown = 0
        else:  # BOSS
            self.max_health = 500
            self.speed = 2
            self.damage = 25
            self.radius = 40
            self.detection_range = 500
            self.attack_range = 350
            self.flee_threshold = 0.1
            self.color = MAGENTA
            self.shoot_cooldown = 0
            self.attack_pattern = 0
        
        self.health = self.max_health
        self.vx = 0
        self.vy = 0
        self.patrol_center = Vector2(x, y)
        self.patrol_radius = 150
        self.patrol_angle = random.uniform(0, math.pi * 2)
    
    def update(self, player, bullets, particles):
        dist_to_player = math.sqrt((player.x - self.x) ** 2 + (player.y - self.y) ** 2)
        health_ratio = self.health / self.max_health
        
        # 状态转换
        if health_ratio < self.flee_threshold:
            self.state = EnemyState.FLEE
        elif dist_to_player < self.attack_range:
            self.state = EnemyState.ATTACK
        elif dist_to_player < self.detection_range:
            self.state = EnemyState.CHASE
        else:
            self.state = EnemyState.PATROL
        
        # 执行行为
        if self.state == EnemyState.PATROL:
            self._patrol()
        elif self.state == EnemyState.CHASE:
            self._chase(player)
        elif self.state == EnemyState.ATTACK:
            return self._attack(player, bullets)
        elif self.state == EnemyState.FLEE:
            self._flee(player)
        
        # 更新位置
        self.x += self.vx
        self.y += self.vy
        
        # 更新冷却
        if hasattr(self, 'shoot_cooldown'):
            self.shoot_cooldown = max(0, self.shoot_cooldown - 1)
        
        return None
    
    def _patrol(self):
        self.patrol_angle += 0.02
        target_x = self.patrol_center.x + math.cos(self.patrol_angle) * self.patrol_radius
        target_y = self.patrol_center.y + math.sin(self.patrol_angle) * self.patrol_radius
        
        dx = target_x - self.x
        dy = target_y - self.y
        dist = math.sqrt(dx ** 2 + dy ** 2)
        
        if dist > 0:
            self.vx = (dx / dist) * self.speed * 0.5
            self.vy = (dy / dist) * self.speed * 0.5
            self.angle = math.atan2(dy, dx)
    
    def _chase(self, player):
        dx = player.x - self.x
        dy = player.y - self.y
        dist = math.sqrt(dx ** 2 + dy ** 2)
        
        if dist > 0:
            self.vx = (dx / dist) * self.speed
            self.vy = (dy / dist) * self.speed
            self.angle = math.atan2(dy, dx)
    
    def _attack(self, player, bullets):
        dx = player.x - self.x
        dy = player.y - self.y
        dist = math.sqrt(dx ** 2 + dy ** 2)
        
        if dist > 0:
            self.angle = math.atan2(dy, dx)
        
        # 保持距离
        if dist < self.attack_range * 0.7:
            self.vx = -(dx / dist) * self.speed * 0.5
            self.vy = -(dy / dist) * self.speed * 0.5
        else:
            self.vx = (dx / dist) * self.speed * 0.3
            self.vy = (dy / dist) * self.speed * 0.3
        
        # 射击
        if self.type == EnemyType.FIGHTER and self.shoot_cooldown <= 0:
            self.shoot_cooldown = 60
            bullet = Bullet(self.x, self.y, self.angle, 8, self.damage, False)
            return bullet
        elif self.type == EnemyType.BOSS:
            return self._boss_attack(bullets)
        
        return None
    
    def _boss_attack(self, bullets):
        if self.shoot_cooldown <= 0:
            self.shoot_cooldown = 30
            
            if self.attack_pattern == 0:
                # 扇形射击
                for i in range(-2, 3):
                    angle = self.angle + i * 0.3
                    bullets.append(Bullet(self.x, self.y, angle, 7, self.damage, False))
            else:
                # 螺旋射击
                for i in range(8):
                    angle = self.angle + (i / 8) * math.pi * 2
                    bullets.append(Bullet(self.x, self.y, angle, 6, self.damage * 0.5, False))
            
            self.attack_pattern = 1 - self.attack_pattern
        
        return None
    
    def _flee(self, player):
        dx = self.x - player.x
        dy = self.y - player.y
        dist = math.sqrt(dx ** 2 + dy ** 2)
        
        if dist > 0:
            self.vx = (dx / dist) * self.speed * 1.5
            self.vy = (dy / dist) * self.speed * 1.5
            self.angle = math.atan2(-dy, -dx)
    
    def take_damage(self, damage, particles):
        self.health -= damage
        
        # 产生粒子效果
        for _ in range(5):
            vx = random.uniform(-3, 3)
            vy = random.uniform(-3, 3)
            particles.append(Particle(self.x, self.y, vx, vy, 20, self.color))
        
        return self.health <= 0
    
    def get_rect(self):
        return pygame.Rect(self.x - self.radius, self.y - self.radius,
                          self.radius * 2, self.radius * 2)
    
    def draw(self, surface, camera):
        screen_x, screen_y = camera.world_to_screen(self.x, self.y)
        
        if self.type == EnemyType.BOSS:
            # 绘制BOSS（六边形）
            points = []
            for i in range(6):
                angle = self.angle + (i / 6) * math.pi * 2
                px = screen_x + math.cos(angle) * self.radius
                py = screen_y + math.sin(angle) * self.radius
                points.append((px, py))
            pygame.draw.polygon(surface, self.color, points)
            pygame.draw.polygon(surface, WHITE, points, 3)
            
            # 绘制血条
            bar_width = 60
            bar_height = 8
            bar_x = screen_x - bar_width // 2
            bar_y = screen_y - self.radius - 15
            draw_bar(surface, bar_x, bar_y, bar_width, bar_height,
                    self.health, self.max_health, RED)
        else:
            # 绘制普通敌人（菱形）
            points = []
            for i in range(4):
                angle = self.angle + (i / 4) * math.pi * 2 + math.pi / 4
                r = self.radius if i % 2 == 0 else self.radius * 0.6
                px = screen_x + math.cos(angle) * r
                py = screen_y + math.sin(angle) * r
                points.append((px, py))
            pygame.draw.polygon(surface, self.color, points)
            pygame.draw.polygon(surface, WHITE, points, 2)

class Galaxy:
    def __init__(self, index, width, height):
        self.index = index
        self.width = width
        self.height = height
        self.name = ["阿尔法星系", "贝塔星系", "伽马星系"][index]
        self.boss_defeated = False
        
        # 生成小行星
        self.asteroids = []
        for _ in range(random.randint(15, 25)):
            x = random.randint(100, width - 100)
            y = random.randint(100, height - 100)
            size = random.randint(1, 3)
            self.asteroids.append(Asteroid(x, y, size))
        
        # 生成资源
        self.resources = []
        for _ in range(random.randint(20, 30)):
            x = random.randint(100, width - 100)
            y = random.randint(100, height - 100)
            r_type = random.choice(list(ResourceType))
            self.resources.append(Resource(x, y, r_type))
        
        # 生成敌人
        self.enemies = []
        num_scouts = random.randint(5, 8)
        num_fighters = random.randint(3, 5)
        
        for _ in range(num_scouts):
            x = random.randint(100, width - 100)
            y = random.randint(100, height - 100)
            self.enemies.append(Enemy(x, y, EnemyType.SCOUT))
        
        for _ in range(num_fighters):
            x = random.randint(100, width - 100)
            y = random.randint(100, height - 100)
            self.enemies.append(Enemy(x, y, EnemyType.FIGHTER))
        
        # BOSS位置
        self.boss_x = width // 2
        self.boss_y = height // 2
        
        # 传送门位置
        self.portal_x = width - 100
        self.portal_y = height // 2
    
    def spawn_boss(self):
        boss = Enemy(self.boss_x, self.boss_y, EnemyType.BOSS)
        self.enemies.append(boss)
        return boss
    
    def draw_background(self, surface, camera):
        # 绘制星空背景
        for i in range(100):
            x = (i * 137) % self.width
            y = (i * 89) % self.height
            screen_x, screen_y = camera.world_to_screen(x, y)
            brightness = (i % 200) + 55
            color = (brightness, brightness, brightness)
            pygame.draw.circle(surface, color, (int(screen_x), int(screen_y)), 1)
        
        # 绘制边界
        corners = [
            camera.world_to_screen(0, 0),
            camera.world_to_screen(self.width, 0),
            camera.world_to_screen(self.width, self.height),
            camera.world_to_screen(0, self.height)
        ]
        pygame.draw.lines(surface, RED, True, corners, 3)
        
        # 绘制传送门
        if self.boss_defeated:
            portal_screen_x, portal_screen_y = camera.world_to_screen(self.portal_x, self.portal_y)
            pygame.draw.circle(surface, CYAN, (int(portal_screen_x), int(portal_screen_y)), 30)
            pygame.draw.circle(surface, WHITE, (int(portal_screen_x), int(portal_screen_y)), 30, 3)
            pygame.draw.circle(surface, BLUE, (int(portal_screen_x), int(portal_screen_y)), 20)
            draw_text(surface, "WARP", 20, int(portal_screen_x), int(portal_screen_y) - 45, CYAN)

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("星际探索 - Star Explorer")
        self.clock = pygame.time.Clock()
        self.running = True
        
        self.state = GameState.MENU
        self.camera = Camera(SCREEN_WIDTH, SCREEN_HEIGHT)
        
        # 游戏数据
        self.score = 0
        self.resources_collected = 0
        self.target_resources = 1000
        
        # 星系
        self.current_galaxy = 0
        self.galaxies = [
            Galaxy(0, 2000, 1500),
            Galaxy(1, 2500, 1800),
            Galaxy(2, 3000, 2000)
        ]
        
        # 玩家
        self.ship = Ship(100, 100)
        
        # 游戏对象
        self.bullets = []
        self.particles = []
        self.boss_spawned = False
        
        # 小地图
        self.minimap_size = 150
        self.minimap_scale = 0.05
        
        # 过渡效果
        self.transition_alpha = 0
        self.transition_speed = 5
        self.warp_timer = 0
    
    def run(self):
        while self.running:
            self._handle_events()
            self._update()
            self._draw()
            self.clock.tick(FPS)
        
        pygame.quit()
        sys.exit()
    
    def _handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.state == GameState.PLAYING:
                        self.state = GameState.PAUSED
                    elif self.state == GameState.PAUSED:
                        self.state = GameState.PLAYING
                
                if event.key == pygame.K_SPACE:
                    if self.state == GameState.MENU:
                        self.state = GameState.PLAYING
                    elif self.state == GameState.GAME_OVER or self.state == GameState.VICTORY:
                        self._reset_game()
                        self.state = GameState.MENU
                
                if event.key == pygame.K_e and self.state == GameState.PLAYING:
                    self._try_interact()
    
    def _update(self):
        if self.state == GameState.PLAYING:
            keys = pygame.key.get_pressed()
            
            # 更新玩家
            self.ship.update(keys)
            
            # 限制玩家在星系范围内
            galaxy = self.galaxies[self.current_galaxy]
            self.ship.x = max(0, min(galaxy.width, self.ship.x))
            self.ship.y = max(0, min(galaxy.height, self.ship.y))
            
            # 更新相机
            self.camera.follow(self.ship.x, self.ship.y)
            
            # 射击
            if keys[pygame.K_SPACE]:
                bullet = self.ship.shoot()
                if bullet:
                    self.bullets.append(bullet)
            
            # 生成BOSS
            if not self.boss_spawned and self.resources_collected >= (self.current_galaxy + 1) * 300:
                galaxy.spawn_boss()
                self.boss_spawned = True
            
            # 更新子弹
            for bullet in self.bullets[:]:
                if not bullet.update():
                    self.bullets.remove(bullet)
            
            # 更新粒子
            for particle in self.particles[:]:
                if not particle.update():
                    self.particles.remove(particle)
            
            # 更新小行星
            for asteroid in galaxy.asteroids:
                asteroid.update()
            
            # 更新敌人
            self._update_enemies()
            
            # 碰撞检测
            self._check_collisions()
            
            # 检查资源收集
            self._check_resource_collection()
            
            # 检查游戏结束条件
            if self.ship.health <= 0:
                self.state = GameState.GAME_OVER
            
            # 检查胜利条件
            if self.current_galaxy == 2 and galaxy.boss_defeated and self.resources_collected >= self.target_resources:
                self.state = GameState.VICTORY
        
        elif self.state == GameState.WARP:
            self.warp_timer -= 1
            if self.warp_timer <= 0:
                self.current_galaxy += 1
                if self.current_galaxy < 3:
                    self.ship.x = 100
                    self.ship.y = galaxy.height // 2
                    self.boss_spawned = False
                    self.bullets.clear()
                    self.state = GameState.PLAYING
                else:
                    self.state = GameState.VICTORY
    
    def _update_enemies(self):
        galaxy = self.galaxies[self.current_galaxy]
        
        for enemy in galaxy.enemies[:]:
            bullet = enemy.update(self.ship, self.bullets, self.particles)
            if bullet:
                self.bullets.append(bullet)
            
            if enemy.health <= 0:
                galaxy.enemies.remove(enemy)
                self.score += 100 if enemy.type == EnemyType.SCOUT else 200 if enemy.type == EnemyType.FIGHTER else 1000
                
                # 掉落资源
                if enemy.type == EnemyType.BOSS:
                    galaxy.boss_defeated = True
                    for _ in range(10):
                        r_type = random.choice(list(ResourceType))
                        rx = enemy.x + random.randint(-50, 50)
                        ry = enemy.y + random.randint(-50, 50)
                        galaxy.resources.append(Resource(rx, ry, r_type))
                
                # 爆炸粒子
                for _ in range(20):
                    vx = random.uniform(-5, 5)
                    vy = random.uniform(-5, 5)
                    self.particles.append(Particle(enemy.x, enemy.y, vx, vy, 40, enemy.color, 5))
    
    def _check_collisions(self):
        galaxy = self.galaxies[self.current_galaxy]
        
        # 子弹与敌人
        for bullet in self.bullets[:]:
            if bullet.is_player:
                for enemy in galaxy.enemies:
                    if bullet.get_rect().colliderect(enemy.get_rect()):
                        if bullet in self.bullets:
                            self.bullets.remove(bullet)
                        if enemy.take_damage(bullet.damage, self.particles):
                            self.score += 100
                        break
            else:
                if bullet.get_rect().colliderect(self.ship.get_rect()):
                    if bullet in self.bullets:
                        self.bullets.remove(bullet)
                    self.ship.take_damage(bullet.damage)
                    # 击中粒子
                    for _ in range(10):
                        vx = random.uniform(-3, 3)
                        vy = random.uniform(-3, 3)
                        self.particles.append(Particle(self.ship.x, self.ship.y, vx, vy, 20, RED))
        
        # 飞船与小行星
        for asteroid in galaxy.asteroids:
            if self.ship.get_rect().colliderect(asteroid.get_rect()):
                self.ship.take_damage(10)
                # 反弹
                dx = self.ship.x - asteroid.x
                dy = self.ship.y - asteroid.y
                dist = math.sqrt(dx ** 2 + dy ** 2)
                if dist > 0:
                    self.ship.vx = (dx / dist) * 5
                    self.ship.vy = (dy / dist) * 5
        
        # 飞船与敌人
        for enemy in galaxy.enemies:
            if self.ship.get_rect().colliderect(enemy.get_rect()):
                self.ship.take_damage(enemy.damage)
                # 反弹
                dx = self.ship.x - enemy.x
                dy = self.ship.y - enemy.y
                dist = math.sqrt(dx ** 2 + dy ** 2)
                if dist > 0:
                    self.ship.vx = (dx / dist) * 3
                    self.ship.vy = (dy / dist) * 3
    
    def _check_resource_collection(self):
        galaxy = self.galaxies[self.current_galaxy]
        
        for resource in galaxy.resources:
            if not resource.collected:
                dist = math.sqrt((self.ship.x - resource.x) ** 2 + (self.ship.y - resource.y) ** 2)
                if dist < self.ship.radius + resource.radius + 20:
                    resource.collected = True
                    self.resources_collected += resource.value
                    
                    if resource.type == ResourceType.FUEL:
                        self.ship.add_fuel(resource.value)
                    elif resource.type == ResourceType.ENERGY:
                        self.ship.shield = min(self.ship.max_shield, self.ship.shield + resource.value * 0.5)
                    
                    # 收集粒子
                    for _ in range(5):
                        vx = random.uniform(-2, 2)
                        vy = random.uniform(-2, 2)
                        self.particles.append(Particle(resource.x, resource.y, vx, vy, 15, YELLOW))
    
    def _try_interact(self):
        galaxy = self.galaxies[self.current_galaxy]
        
        # 检查传送门
        if galaxy.boss_defeated:
            dist = math.sqrt((self.ship.x - galaxy.portal_x) ** 2 + (self.ship.y - galaxy.portal_y) ** 2)
            if dist < 50:
                self.state = GameState.WARP
                self.warp_timer = 60
    
    def _reset_game(self):
        self.ship = Ship(100, 100)
        self.score = 0
        self.resources_collected = 0
        self.current_galaxy = 0
        self.boss_spawned = False
        self.bullets.clear()
        self.particles.clear()
        
        # 重置星系
        self.galaxies = [
            Galaxy(0, 2000, 1500),
            Galaxy(1, 2500, 1800),
            Galaxy(2, 3000, 2000)
        ]
    
    def _draw(self):
        self.screen.fill(BLACK)
        
        if self.state == GameState.MENU:
            self._draw_menu()
        elif self.state == GameState.PLAYING or self.state == GameState.PAUSED:
            self._draw_game()
        elif self.state == GameState.WARP:
            self._draw_warp()
        elif self.state == GameState.GAME_OVER:
            self._draw_game_over()
        elif self.state == GameState.VICTORY:
            self._draw_victory()
        
        pygame.display.flip()
    
    def _draw_menu(self):
        draw_text(self.screen, "星际探索", 72, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3, CYAN)
        draw_text(self.screen, "STAR EXPLORER", 36, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3 + 60, WHITE)
        
        draw_text(self.screen, "按空格键开始游戏", 32, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 50, YELLOW)
        
        # 操作说明
        instructions = [
            "WASD / 方向键 - 移动",
            "空格 - 射击",
            "Shift - 加速（消耗燃料）",
            "Ctrl - 刹车",
            "E - 交互（传送门）",
            "ESC - 暂停"
        ]
        
        for i, text in enumerate(instructions):
            draw_text(self.screen, text, 24, SCREEN_WIDTH // 2, SCREEN_HEIGHT * 2 // 3 + i * 30, LIGHT_GRAY)
    
    def _draw_game(self):
        galaxy = self.galaxies[self.current_galaxy]
        
        # 绘制背景
        galaxy.draw_background(self.screen, self.camera)
        
        # 绘制资源
        for resource in galaxy.resources:
            resource.draw(self.screen, self.camera)
        
        # 绘制小行星
        for asteroid in galaxy.asteroids:
            asteroid.draw(self.screen, self.camera)
        
        # 绘制敌人
        for enemy in galaxy.enemies:
            enemy.draw(self.screen, self.camera)
        
        # 绘制子弹
        for bullet in self.bullets:
            bullet.draw(self.screen, self.camera)
        
        # 绘制粒子
        for particle in self.particles:
            particle.draw(self.screen, self.camera)
        
        # 绘制玩家
        self.ship.draw(self.screen, self.camera)
        
        # 绘制UI
        self._draw_ui()
        
        # 暂停菜单
        if self.state == GameState.PAUSED:
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            overlay.set_alpha(180)
            overlay.fill(BLACK)
            self.screen.blit(overlay, (0, 0))
            draw_text(self.screen, "暂停", 64, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2, YELLOW)
            draw_text(self.screen, "按 ESC 继续", 28, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 60, WHITE)
    
    def _draw_ui(self):
        galaxy = self.galaxies[self.current_galaxy]
        
        # 顶部信息栏
        pygame.draw.rect(self.screen, DARK_GRAY, (0, 0, SCREEN_WIDTH, 50))
        pygame.draw.line(self.screen, WHITE, (0, 50), (SCREEN_WIDTH, 50), 2)
        
        draw_text(self.screen, f"分数: {self.score}", 24, 100, 25)
        draw_text(self.screen, f"资源: {self.resources_collected}/{self.target_resources}", 24, 300, 25, YELLOW)
        draw_text(self.screen, f"燃料: {int(self.ship.fuel)}", 24, 500, 25, ORANGE)
        draw_text(self.screen, f"星系: {galaxy.name}", 24, SCREEN_WIDTH - 150, 25, CYAN)
        
        # 左侧状态栏
        bar_width = 200
        bar_height = 20
        
        draw_text(self.screen, "生命值", 20, 20, 70, WHITE, center=False)
        draw_bar(self.screen, 20, 95, bar_width, bar_height, 
                self.ship.health, self.ship.max_health, GREEN)
        draw_text(self.screen, f"{int(self.ship.health)}/{self.ship.max_health}", 
                 16, 20 + bar_width // 2, 95 + bar_height // 2)
        
        draw_text(self.screen, "护盾", 20, 20, 130, WHITE, center=False)
        draw_bar(self.screen, 20, 155, bar_width, bar_height,
                self.ship.shield, self.ship.max_shield, BLUE)
        draw_text(self.screen, f"{int(self.ship.shield)}/{self.ship.max_shield}",
                 16, 20 + bar_width // 2, 155 + bar_height // 2)
        
        # 小地图
        minimap_x = SCREEN_WIDTH - self.minimap_size - 20
        minimap_y = 70
        
        pygame.draw.rect(self.screen, DARK_GRAY, (minimap_x, minimap_y, self.minimap_size, self.minimap_size))
        pygame.draw.rect(self.screen, WHITE, (minimap_x, minimap_y, self.minimap_size, self.minimap_size), 2)
        
        # 在小地图上绘制
        map_center_x = minimap_x + self.minimap_size // 2
        map_center_y = minimap_y + self.minimap_size // 2
        
        # 玩家位置
        player_map_x = map_center_x + (self.ship.x - galaxy.width // 2) * self.minimap_scale
        player_map_y = map_center_y + (self.ship.y - galaxy.height // 2) * self.minimap_scale
        pygame.draw.circle(self.screen, CYAN, (int(player_map_x), int(player_map_y)), 4)
        
        # 敌人位置
        for enemy in galaxy.enemies:
            enemy_map_x = map_center_x + (enemy.x - galaxy.width // 2) * self.minimap_scale
            enemy_map_y = map_center_y + (enemy.y - galaxy.height // 2) * self.minimap_scale
            color = RED if enemy.type != EnemyType.BOSS else MAGENTA
            pygame.draw.circle(self.screen, color, (int(enemy_map_x), int(enemy_map_y)), 2)
        
        # 传送门位置
        if galaxy.boss_defeated:
            portal_map_x = map_center_x + (galaxy.portal_x - galaxy.width // 2) * self.minimap_scale
            portal_map_y = map_center_y + (galaxy.portal_y - galaxy.height // 2) * self.minimap_scale
            pygame.draw.circle(self.screen, YELLOW, (int(portal_map_x), int(portal_map_y)), 5)
        
        draw_text(self.screen, "小地图", 16, minimap_x + self.minimap_size // 2, minimap_y - 10)
        
        # 底部武器栏
        weapon_y = SCREEN_HEIGHT - 60
        pygame.draw.rect(self.screen, DARK_GRAY, (0, weapon_y, SCREEN_WIDTH, 60))
        pygame.draw.line(self.screen, WHITE, (0, weapon_y), (SCREEN_WIDTH, weapon_y), 2)
        
        draw_text(self.screen, "武器: 激光炮", 24, 100, weapon_y + 30)
        draw_text(self.screen, f"伤害: {self.ship.weapon_damage * self.ship.upgrades['weapon']}", 
                 20, 250, weapon_y + 30, YELLOW)
        draw_text(self.screen, f"速度等级: {self.ship.upgrades['speed']}", 20, 400, weapon_y + 30, CYAN)
        draw_text(self.screen, f"护盾等级: {self.ship.upgrades['shield']}", 20, 550, weapon_y + 30, BLUE)
        
        # BOSS警告
        if self.boss_spawned and not galaxy.boss_defeated:
            for enemy in galaxy.enemies:
                if enemy.type == EnemyType.BOSS:
                    draw_text(self.screen, "⚠ BOSS战 ⚠", 36, SCREEN_WIDTH // 2, 100, RED)
                    break
    
    def _draw_warp(self):
        # 扭曲效果
        for i in range(0, SCREEN_WIDTH, 10):
            offset = random.randint(-20, 20)
            color_value = random.randint(100, 255)
            pygame.draw.line(self.screen, (color_value, color_value, 255), 
                           (i, 0), (i + offset, SCREEN_HEIGHT), 2)
        
        draw_text(self.screen, "WARPING...", 64, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2, CYAN)
    
    def _draw_game_over(self):
        draw_text(self.screen, "游戏结束", 72, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3, RED)
        draw_text(self.screen, f"最终分数: {self.score}", 36, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2, WHITE)
        draw_text(self.screen, f"收集资源: {self.resources_collected}", 32, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 50, YELLOW)
        draw_text(self.screen, "按空格键返回主菜单", 28, SCREEN_WIDTH // 2, SCREEN_HEIGHT * 2 // 3, LIGHT_GRAY)
    
    def _draw_victory(self):
        draw_text(self.screen, "胜利！", 72, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3, GOLD := (255, 215, 0))
        draw_text(self.screen, "你已抵达未知边境", 36, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3 + 60, CYAN)
        draw_text(self.screen, f"最终分数: {self.score}", 32, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2, WHITE)
        draw_text(self.screen, f"收集资源: {self.resources_collected}/{self.target_resources}", 
                 28, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 40, YELLOW)
        draw_text(self.screen, "按空格键返回主菜单", 28, SCREEN_WIDTH // 2, SCREEN_HEIGHT * 2 // 3, LIGHT_GRAY)

if __name__ == "__main__":
    game = Game()
    game.run()
