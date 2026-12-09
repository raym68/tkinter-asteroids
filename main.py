"""Окно Pygame, ввод, отрисовка и игровой цикл."""
import math
from pathlib import Path

import pygame

import settings as cfg
from game import Game

ASSETS = Path(__file__).resolve().parent / 'assets'
KEYS = {
    pygame.K_LEFT: 'Left',
    pygame.K_RIGHT: 'Right',
    pygame.K_UP: 'Up',
    pygame.K_SPACE: 'space',
}


def load_image(name):
    return pygame.image.load(str(ASSETS / (name + '.gif'))).convert_alpha()


def tiles(name):
    """Разделить полоску изображений на квадратные кадры."""
    sheet = load_image(name)
    size = sheet.get_height()
    return [sheet.subsurface((x, 0, size, size))
            for x in range(0, sheet.get_width(), size)]


class Window:
    def __init__(self):
        self.screen = pygame.display.set_mode((cfg.WIDTH, cfg.HEIGHT))
        pygame.display.set_caption('Астероиды')
        self.game = Game()
        self.keys = set()
        self.space = load_image('space')
        self.belt = load_image('belt')
        self.offset = 0
        self.sprites = {name: tiles(name) for name in ('ship', 'thrust', 'rock', 'blast')}
        radius = cfg.SHOT_R
        self.shot = pygame.Surface((2 * radius, 2 * radius), pygame.SRCALPHA)
        pygame.draw.circle(self.shot, '#ffcb75', (radius, radius), radius)
        self.card = pygame.Rect(0, 0, cfg.CARD_W, cfg.CARD_H)
        self.card.center = self.screen.get_rect().center
        self.fonts = {size: pygame.font.SysFont('arial,dejavusans,helvetica', size, bold=True)
                      for size in (15, 18, 20, 44)}

    def events(self):
        """Обработать очередь событий. Закрытие окна завершает цикл."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.WINDOWFOCUSLOST:
                self.keys.clear()
            elif event.type == pygame.KEYDOWN and event.key in KEYS:
                self.keys.add(KEYS[event.key])
            elif event.type == pygame.KEYUP and event.key in KEYS:
                self.keys.discard(KEYS[event.key])
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if not self.game.active and self.card.collidepoint(event.pos):
                    self.keys.clear()
                    self.game.start()
        return True

    def wrapped(self, x, y, image):
        """Показать части изображения, пересекающие края поля."""
        rect = image.get_rect(center=(round(x), round(y)))
        xs = [rect.x]
        ys = [rect.y]
        if rect.left < 0:
            xs.append(rect.x + cfg.WIDTH)
        elif rect.right > cfg.WIDTH:
            xs.append(rect.x - cfg.WIDTH)
        if rect.top < 0:
            ys.append(rect.y + cfg.HEIGHT)
        elif rect.bottom > cfg.HEIGHT:
            ys.append(rect.y - cfg.HEIGHT)
        for left in xs:
            for top in ys:
                self.screen.blit(image, (left, top))

    def body(self, obj, name):
        frames = self.sprites[name]
        index = round(obj.angle * len(frames) / math.tau) % len(frames)
        self.wrapped(obj.x, obj.y, frames[index])

    def label(self, x, y, text, size, color, anchor='center'):
        image = self.fonts[size].render(text, True, color)
        rect = image.get_rect(**{anchor: (x, y)})
        self.screen.blit(image, rect)

    def splash(self):
        x, y = self.card.center
        pygame.draw.rect(self.screen, '#101f30', self.card)
        pygame.draw.rect(self.screen, '#61afad', self.card, 1)
        self.label(x, y - 36, 'АСТЕРОИДЫ', 44, '#e0f6f0')
        prompt = 'Начать заново' if self.game.lives == 0 else 'Начать полёт'
        self.label(x, y + 15, prompt + '  ·  щелчок мышью', 20, '#83e6cf')
        self.label(x, y + 55, '← →  поворот     ↑  тяга     Пробел  выстрел',
                   15, '#a5b9c5')

    def draw(self):
        self.screen.blit(self.space, (0, 0))
        offset = int(self.offset)
        self.screen.blit(self.belt, (-offset, 0))
        self.screen.blit(self.belt, (cfg.WIDTH - offset, 0))
        game = self.game
        if game.active:
            self.body(game.ship, 'thrust' if 'Up' in self.keys else 'ship')
            for rock in game.rocks:
                self.body(rock, 'rock')
            for shot in game.shots:
                self.wrapped(shot.x, shot.y, self.shot)
            frames = self.sprites['blast']
            for blast in game.blasts:
                index = int(blast.age / cfg.BLAST_TIME * len(frames))
                self.wrapped(blast.x, blast.y, frames[index])
        else:
            self.splash()
        self.label(24, 26, f'ЖИЗНИ   {game.lives}', 18, '#9ee5d4', 'midleft')
        self.label(cfg.WIDTH - 24, 26, f'ОЧКИ   {game.score:03d}', 18, '#eef3ef', 'midright')
        pygame.display.flip()

    def run(self):
        """Обновлять физику фиксированными шагами между кадрами."""
        clock = pygame.time.Clock()
        lag = 0
        while self.events():
            elapsed = min(clock.tick(cfg.FPS) / 1000, 0.2)
            self.offset = (self.offset + elapsed * cfg.BELT_SPEED) % cfg.WIDTH
            lag += elapsed
            while lag >= cfg.STEP:
                self.game.step(self.keys)
                lag -= cfg.STEP
            self.draw()


if __name__ == '__main__':
    pygame.init()
    try:
        Window().run()
    finally:
        pygame.quit()
