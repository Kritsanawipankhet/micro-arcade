from time import sleep_ms, ticks_diff, ticks_ms

from adapters.wokwi.display import WokwiDisplay
from adapters.wokwi.input import WokwiInput
from core.engine import Engine
from core.game_manager import GameManager
from games.dino.game import DinoGame
from scenes.launcher import Launcher

REPORT_FPS = True


def main():
    display = WokwiDisplay()
    input_source = WokwiInput()
    manager = GameManager()
    manager.register("dino", DinoGame, "Dino Runner")
    engine = Engine(display, input_source, Launcher(manager))
    frame_ms = 33
    previous = ticks_ms()
    report_started = previous
    frames = 0
    render_us = 0
    try:
        while True:
            started = ticks_ms()
            if not engine.step(ticks_diff(started, previous) / 1000):
                break
            previous = started
            if REPORT_FPS:
                frames += 1
                render_us += display.last_render_us
                now = ticks_ms()
                elapsed = ticks_diff(now, report_started)
                if elapsed >= 1000:
                    fps = frames * 1000 / elapsed
                    avg_ms = render_us / frames / 1000
                    print(f"FPS: {fps:.1f} | display update avg: {avg_ms:.2f} ms")
                    report_started = now
                    frames = 0
                    render_us = 0
            remaining = frame_ms - ticks_diff(ticks_ms(), started)
            if remaining > 0:
                sleep_ms(remaining)
    finally:
        manager.close()


if __name__ == "__main__":
    main()
