class BaseGame:
    def on_enter(self):
        # Games can override this hook when they need setup on entry.
        pass

    def update(self, dt, buttons):
        raise NotImplementedError

    def render(self, display):
        raise NotImplementedError

    def on_exit(self):
        # Games can override this hook when they need cleanup on exit.
        pass
