"""Stack-based ScreenManager for multi-screen pygame navigation."""


class Screen:
    """Base class for GUI screens and modal overlays."""

    is_overlay = False

    def __init__(self, manager):
        self.manager = manager

    def on_enter(self):
        pass

    def on_exit(self):
        pass

    def handle_event(self, event):
        pass

    def update(self, elapsed_ms):
        pass

    def draw(self, surface, renderer):
        pass


class ScreenManager:
    """Manages a stack of screens where overlays render above the base screen."""

    def __init__(self, project_root):
        self.project_root = project_root
        self.stack = []
        self.running = True

    @property
    def current(self):
        return self.stack[-1] if self.stack else None

    def push(self, screen):
        self.stack.append(screen)
        screen.on_enter()

    def pop(self):
        if not self.stack:
            return None
        top = self.stack.pop()
        top.on_exit()
        return top

    def replace(self, screen):
        if self.stack:
            old = self.stack.pop()
            old.on_exit()
        self.stack.append(screen)
        screen.on_enter()

    def reset_to(self, screen):
        while self.stack:
            old = self.stack.pop()
            old.on_exit()
        self.stack.append(screen)
        screen.on_enter()

    def quit(self):
        while self.stack:
            old = self.stack.pop()
            old.on_exit()
        self.running = False

    def handle_event(self, event):
        if self.stack:
            self.stack[-1].handle_event(event)

    def update(self, elapsed_ms):
        if self.stack:
            self.stack[-1].update(elapsed_ms)

    def draw(self, surface, renderer):
        if not self.stack:
            return
        base_index = len(self.stack) - 1
        while base_index > 0 and self.stack[base_index].is_overlay:
            base_index -= 1
        for screen in self.stack[base_index:]:
            screen.draw(surface, renderer)
