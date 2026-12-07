"""Модель игры. Один вызов step продвигает мир на фиксированный шаг."""
import math
import random
from dataclasses import dataclass

import settings as cfg


@dataclass
class Body:
    """Положение, скорость и ориентация объекта в тороидальном мире."""

    radius = 0
    x: float
    y: float
    vx: float = 0
    vy: float = 0
    angle: float = 0
    spin: float = 0

    def move(self):
        """Продвинуть объект, сохраняя скорость при переходе через край."""
        self.x = (self.x + self.vx * cfg.STEP) % cfg.WIDTH
        self.y = (self.y + self.vy * cfg.STEP) % cfg.HEIGHT
        self.angle = (self.angle + self.spin * cfg.STEP) % math.tau

    def distance(self, other):
        """Вычислить кратчайшее расстояние с учётом обоих швов поля."""
        dx = (self.x - other.x + cfg.WIDTH / 2) % cfg.WIDTH - cfg.WIDTH / 2
        dy = (self.y - other.y + cfg.HEIGHT / 2) % cfg.HEIGHT - cfg.HEIGHT / 2
        return math.hypot(dx, dy)


    def touches(self, other):
        """Проверить пересечение по радиусам двух объектов."""
        return self.distance(other) <= self.radius + other.radius


@dataclass
class Ship(Body):
    """Корабль игрока."""

    radius = cfg.SHIP_R


@dataclass
class Asteroid(Body):
    """Вращающийся астероид."""

    radius = cfg.ROCK_R


@dataclass
class Missile(Body):
    """Ракета, которая исчезает по окончании времени полёта."""

    radius = cfg.SHOT_R
    remaining: float = cfg.SHOT_TIME


@dataclass
class Blast:
    """Координаты взрыва и время с начала его анимации."""

    x: float
    y: float
    age: float = 0


class Game:
    """Управляет раундом, движением, попаданиями и возрождением."""

    def __init__(self):
        """Подготовить начальные показания и показать заставку."""
        self.start()
        self.active = False

    def start(self):
        """Сбросить счёт, запас кораблей и объекты нового раунда."""
        self.active = True
        self.score, self.lives = 0, cfg.LIVES
        self.ship = Ship(cfg.WIDTH / 2, cfg.HEIGHT / 2)
        self.rocks, self.shots, self.blasts = [], [], []
        self.spawn_in, self.reload = 0, 0

    def spawn(self):
        """Добавить астероид со случайной скоростью вдали от корабля."""
        rock = Asteroid(random.randrange(cfg.WIDTH), random.randrange(cfg.HEIGHT))
        if rock.distance(self.ship) < cfg.SAFE_DISTANCE:
            return
        direction = random.random() * math.tau
        speed = random.uniform(*cfg.ROCK_SPEED)
        rock.vx, rock.vy = speed * math.cos(direction), speed * math.sin(direction)
        rock.angle = random.random() * math.tau
        rock.spin = random.uniform(-cfg.SPIN, cfg.SPIN)
        self.rocks.append(rock)

    def pilot(self, keys):
        """Применить вращение, тягу или торможение и команду выстрела."""
        ship = self.ship
        ship.spin = cfg.TURN * (('Right' in keys) - ('Left' in keys))
        ship.angle = (ship.angle + ship.spin * cfg.STEP) % math.tau
        ship.spin = 0
        dx, dy = math.cos(ship.angle), math.sin(ship.angle)
        if 'Up' in keys:
            ship.vx += cfg.ACCEL * cfg.STEP * dx
            ship.vy += cfg.ACCEL * cfg.STEP * dy
            factor = max(1, math.hypot(ship.vx, ship.vy) / cfg.MAX_SPEED)
            ship.vx /= factor
            ship.vy /= factor
        else:
            ship.vx *= math.exp(-cfg.DRAG * cfg.STEP)
            ship.vy *= math.exp(-cfg.DRAG * cfg.STEP)
            if math.hypot(ship.vx, ship.vy) < cfg.STOP:
                ship.vx = ship.vy = 0
        ship.move()
        self.reload -= cfg.STEP
        if 'space' in keys and self.reload <= 0:
            self.shots.append(Missile(ship.x + cfg.NOSE * dx,
                                      ship.y + cfg.NOSE * dy,
                                      cfg.SHOT_SPEED * dx, cfg.SHOT_SPEED * dy))
            self.reload = cfg.RELOAD

    def collide(self):
        """Разрешить попадания ракет, затем одну потерю корабля за шаг."""
        for shot in self.shots[:]:
            for rock in self.rocks:
                if shot.touches(rock):
                    self.rocks.remove(rock)
                    self.shots.remove(shot)
                    self.blasts.append(Blast(rock.x, rock.y))
                    self.score += 1
                    break
        for rock in self.rocks:
            if self.ship.touches(rock):
                self.blasts.append(Blast(rock.x, rock.y))
                self.rocks.remove(rock)
                if self.lives == 0:
                    self.active = False
                else:
                    self.lives -= 1
                    self.ship = Ship(cfg.WIDTH / 2, cfg.HEIGHT / 2)
                break

    def step(self, keys):
        """Обновить физику и таймеры во время активного раунда."""
        if not self.active:
            return
        self.spawn_in -= cfg.STEP
        if self.spawn_in <= 0:
            self.spawn()
            self.spawn_in = cfg.SPAWN
        self.pilot(keys)
        for rock in self.rocks:
            rock.move()
        for shot in self.shots:
            shot.move()
            shot.remaining -= cfg.STEP
        self.shots = [s for s in self.shots if s.remaining > 0]
        for blast in self.blasts:
            blast.age += cfg.STEP
        self.blasts = [b for b in self.blasts if b.age < cfg.BLAST_TIME]
        self.collide()
