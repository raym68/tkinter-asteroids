"""Окно Tkinter, загрузка спрайтов, обработка ввода и отрисовка."""
import math
from pathlib import Path
from time import monotonic
import tkinter as tk

import settings as cfg
from game import Game

ASSETS = Path(__file__).resolve().parent / 'assets'


def tiles(name):
    """Разрезать горизонтальный GIF-атлас на квадратные кадры."""
    sheet = tk.PhotoImage(file=str(ASSETS / (name + '.gif')))
    size = sheet.height()
    frames = []
    for left in range(0, sheet.width(), size):
        tile = tk.PhotoImage(width=size, height=size)
        tile.tk.call(str(tile), 'copy', str(sheet), '-from',
                     left, 0, left + size, size, '-to', 0, 0)
        frames.append(tile)
    return frames


class Window:
    """Связывает модель с Canvas и циклом событий Tk."""

    def __init__(self, root):
        """Создать сцену и зарегистрировать обработчики мыши и клавиш."""
        root.title('Астероиды')
        root.resizable(False, False)
        self.canvas = tk.Canvas(root, width=cfg.WIDTH, height=cfg.HEIGHT,
                                bg='#09121e', highlightthickness=0)
        self.canvas.pack()
        self.game = Game()
        self.keys = set()
        self.sprites = {s: tiles(s) for s in ('rock', 'ship', 'thrust', 'blast')}
        self.space = tk.PhotoImage(file=str(ASSETS / 'space.gif'))
        self.belt = tk.PhotoImage(file=str(ASSETS / 'belt.gif'))
        self.canvas.create_image(0, 0, image=self.space, anchor='nw')
        self.belts = [self.canvas.create_image(x, 0, image=self.belt, anchor='nw')
                      for x in (0, cfg.WIDTH)]
        self.offset = self.lag = 0
        self.last = monotonic()
        self.canvas.bind('<Button-1>', self.click)
        root.bind('<KeyPress>', lambda e: self.keys.add(e.keysym))
        root.bind('<KeyRelease>', lambda e: self.keys.discard(e.keysym))
        root.bind('<FocusOut>', lambda e: self.keys.clear())
        self.tick()

    def click(self, event):
        """Начать игру только при щелчке внутри прямоугольника заставки."""
        inside = (abs(event.x - cfg.WIDTH / 2) <= cfg.CARD_W / 2
                  and abs(event.y - cfg.HEIGHT / 2) <= cfg.CARD_H / 2)
        if inside and not self.game.active:
            self.keys.clear()
            self.game.start()
            self.canvas.focus_set()

    def wrapped(self, x, y, image):
        """Показать спрайт и его видимые части за противоположными краями."""
        dx = [x]
        dy = [y]
        if x < image.width() / 2:
            dx.append(x + cfg.WIDTH)
        elif x > cfg.WIDTH - image.width() / 2:
            dx.append(x - cfg.WIDTH)
        if y < image.height() / 2:
            dy.append(y + cfg.HEIGHT)
        elif y > cfg.HEIGHT - image.height() / 2:
            dy.append(y - cfg.HEIGHT)
        for cx in dx:
            for cy in dy:
                self.canvas.create_image(cx, cy, image=image, tags='frame')

    def body(self, obj, name):
        """Выбрать ракурс по направлению объекта и нарисовать спрайт."""
        frames = self.sprites[name]
        index = round(obj.angle * len(frames) / math.tau) % len(frames)
        self.wrapped(obj.x, obj.y, frames[index])

    def label(self, x, y, value, size, color, anchor='center'):
        """Вывести текст поверх фона или панели."""
        self.canvas.create_text(x, y, text=value, fill=color, anchor=anchor,
                                font=('Helvetica', size, 'bold'), tags='frame')

    def splash(self):
        """Нарисовать активную карточку начала или повторного запуска."""
        x, y = cfg.WIDTH / 2, cfg.HEIGHT / 2
        self.canvas.create_rectangle(
            x - cfg.CARD_W / 2, y - cfg.CARD_H / 2,
            x + cfg.CARD_W / 2, y + cfg.CARD_H / 2,
            fill='#101f30', outline='#61afad', tags='frame')
        self.label(x, y - 36, 'АСТЕРОИДЫ', 36, '#e0f6f0')
        prompt = 'Начать заново' if self.game.lives == 0 else 'Начать полёт'
        self.label(x, y + 15, prompt + '  ·  щелчок мышью', 15, '#83e6cf')
        self.label(x, y + 55, '← →  поворот     ↑  тяга     Пробел  выстрел',
                   11, '#a5b9c5')

    def draw(self):
        """Обновить фон, объекты, заставку и счётчики."""
        c, game = self.canvas, self.game
        c.delete('frame')
        for index, belt in enumerate(self.belts):
            c.coords(belt, index * cfg.WIDTH - self.offset, 0)
        if game.active:
            self.body(game.ship, 'thrust' if 'Up' in self.keys else 'ship')
            for rock in game.rocks:
                self.body(rock, 'rock')
            for shot in game.shots:
                r = cfg.SHOT_R
                c.create_oval(shot.x-r, shot.y-r, shot.x+r, shot.y+r,
                              fill='#ffcb75', outline='', tags='frame')
            frames = self.sprites['blast']
            for blast in game.blasts:
                index = int(blast.age / cfg.BLAST_TIME * len(frames))
                self.wrapped(blast.x, blast.y, frames[index])
        else:
            self.splash()
        self.label(24, 26, f'ЖИЗНИ   {game.lives}', 13, '#9ee5d4', 'w')
        self.label(cfg.WIDTH - 24, 26, f'ОЧКИ   {game.score:03d}', 13,
                   '#eef3ef', 'e')

    def tick(self):
        """Продвигать модель фиксированными шагами между кадрами Tk."""
        now = monotonic()
        elapsed = min(now - self.last, 0.2)
        self.last = now
        self.lag += elapsed
        self.offset = (self.offset + elapsed * cfg.BELT_SPEED) % cfg.WIDTH
        while self.lag >= cfg.STEP:
            self.game.step(self.keys)
            self.lag -= cfg.STEP
        self.draw()
        self.canvas.after(cfg.REFRESH_MS, self.tick)


if __name__ == '__main__':
    window = tk.Tk()
    Window(window)
    window.mainloop()
