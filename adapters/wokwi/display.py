from time import ticks_diff, ticks_us

from framebuf import RGB565, FrameBuffer
from ili9341 import Display as ILI9341
from ili9341 import color565
from machine import SPI, Pin

from contracts.display import Display


class WokwiDisplay(Display):
    WIDTH = 320
    HEIGHT = 240
    TILE = 16
    COLUMNS = WIDTH // TILE
    ROWS = HEIGHT // TILE

    def __init__(self):
        # GPIO 19 is a button. Use an unwired input for the SPI read line.
        spi = SPI(2, baudrate=10_000_000, sck=Pin(18), mosi=Pin(23), miso=Pin(35))
        self._lcd = ILI9341(
            spi,
            cs=Pin(21),
            dc=Pin(22),
            rst=Pin(4),
            width=self.WIDTH,
            height=self.HEIGHT,
            rotation=90,
        )
        self._previous = []
        self._current = []
        self._dirty = bytearray(self.COLUMNS * self.ROWS)
        self._pixels = memoryview(bytearray(self.WIDTH * self.TILE * 2))
        self.last_render_us = 0

    def clear(self):
        self._current.clear()

    def rect(self, x, y, width, height, color):
        left = max(0, x)
        top = max(0, y)
        right = min(self.WIDTH, x + width)
        bottom = min(self.HEIGHT, y + height)
        if right > left and bottom > top:
            self._current.append((left, top, right, bottom, self._color(color), None))

    def text(self, value, x, y, color):
        if 0 <= x < self.WIDTH and 0 <= y <= self.HEIGHT - 8:
            visible = str(value)[: (self.WIDTH - x) // 8]
            if visible:
                self._current.append(
                    (x, y, x + len(visible) * 8, y + 8, self._color(color), visible)
                )

    @staticmethod
    def _color(rgb):
        color = color565(*rgb)
        # MicroPython stores RGB565 little-endian. The panel reads high byte first.
        return ((color & 0xFF) << 8) | (color >> 8)

    def _mark(self, command):
        left, top, right, bottom, _, _ = command
        for row in range(top // self.TILE, (bottom - 1) // self.TILE + 1):
            offset = row * self.COLUMNS
            for column in range(left // self.TILE, (right - 1) // self.TILE + 1):
                self._dirty[offset + column] = 1

    def _draw_strip(self, left, top, right):
        width = right - left
        bottom = top + self.TILE
        pixels = self._pixels[: width * self.TILE * 2]
        frame = FrameBuffer(pixels, width, self.TILE, RGB565)
        frame.fill(0)
        for x, y, x_end, y_end, color, value in self._current:
            if x >= right or x_end <= left or y >= bottom or y_end <= top:
                continue
            if value is None:
                frame.fill_rect(x - left, y - top, x_end - x, y_end - y, color)
            else:
                frame.text(value, x - left, y - top, color)
        self._lcd.draw_sprite(pixels, left, top, width, self.TILE)

    def _mark_changed_commands(self):
        for previous, current in zip(self._previous, self._current):
            if previous != current:
                self._mark(previous)
                self._mark(current)
        for command in self._previous[len(self._current) :]:
            self._mark(command)
        for command in self._current[len(self._previous) :]:
            self._mark(command)

    def present(self):
        self.last_render_us = 0
        if self._current == self._previous:
            return
        started = ticks_us()
        self._mark_changed_commands()

        for row in range(self.ROWS):
            offset = row * self.COLUMNS
            column = 0
            while column < self.COLUMNS:
                if not self._dirty[offset + column]:
                    column += 1
                    continue
                start = column
                while column < self.COLUMNS and self._dirty[offset + column]:
                    self._dirty[offset + column] = 0
                    column += 1
                self._draw_strip(start * self.TILE, row * self.TILE, column * self.TILE)
        self._previous, self._current = self._current, self._previous
        self.last_render_us = ticks_diff(ticks_us(), started)
