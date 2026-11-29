from time import ticks_diff, ticks_ms

from machine import Pin

from contracts.input import Input


class WokwiInput(Input):
    PINS = (
        ("up", 32),
        ("down", 33),
        ("left", 25),
        ("right", 26),
        ("jump", 27),
        ("restart", 14),
        ("confirm", 13),
        ("back", 19),
    )
    DEBOUNCE_MS = 20

    def __init__(self):
        super().__init__()
        now = ticks_ms()
        self._buttons = []
        for action, gpio in self.PINS:
            pin = Pin(gpio, Pin.IN, Pin.PULL_UP)
            self._buttons.append([action, pin, False, pin.value() == 0, now])
        self._held = set()

    def poll(self):
        now = ticks_ms()
        for state in self._buttons:
            action, pin, held, candidate, changed_at = state
            pressed = pin.value() == 0
            if pressed != candidate:
                state[3] = pressed
                state[4] = now
            elif pressed != held and ticks_diff(now, changed_at) >= self.DEBOUNCE_MS:
                state[2] = pressed
                if pressed:
                    self._held.add(action)
                else:
                    self._held.discard(action)
        return self._held.copy()
