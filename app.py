"""Dev Screen viewer: the last run recorded by devscreen.py, and a history of runs.

LEFT/RIGHT: Last run / History. UP/DOWN: scroll the log or history.
CONFIRM on History: clear it. CANCEL: exit.

License: MIT
"""
import json
import app

from app_components.tokens import clear_background
from events.input import Buttons, BUTTON_TYPES

from . import devscreen

VIEWS = ("Last run", "History")


def read_last():
    try:
        with open(devscreen.DIR + "/last.json") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def read_history():
    try:
        with open(devscreen.DIR + "/history.txt") as f:
            return [ln for ln in f.read().split("\n") if ln]
    except OSError:
        return []


class DevScreenApp(app.App):
    def __init__(self):
        super().__init__()
        self.buttons = Buttons(self)
        self.view = 0
        self.scroll = 0
        self.last = read_last()
        self.history = read_history()

    def update(self, delta):
        b = self.buttons
        if b.pressed(BUTTON_TYPES["CANCEL"]):
            b.clear()
            self.terminate()
        elif b.pressed(BUTTON_TYPES["RIGHT"]) or b.pressed(BUTTON_TYPES["LEFT"]):
            b.clear()
            self.view = (self.view + 1) % len(VIEWS)
            self.scroll = 0
            self.last, self.history = read_last(), read_history()
        elif b.pressed(BUTTON_TYPES["UP"]):
            b.clear()
            self.scroll = max(0, self.scroll - 1)
        elif b.pressed(BUTTON_TYPES["DOWN"]):
            b.clear()
            self.scroll += 1
        elif b.pressed(BUTTON_TYPES["CONFIRM"]):
            b.clear()
            if VIEWS[self.view] == "History":
                try:
                    import os
                    os.remove(devscreen.DIR + "/history.txt")
                except OSError:
                    pass
                self.history = []

    def draw(self, ctx):
        clear_background(ctx)
        if VIEWS[self.view] == "Last run":
            if not self.last:
                self.text(ctx, "No runs recorded yet", 0, 0, 15)
                self.text(ctx, "import devscreen in a script", 0, 22, 12)
                return
            r = self.last
            st = {"title": r.get("name", ""), "level": r.get("level", "idle"),
                  "lines": [r.get("msg", ""), "took " + (r.get("elapsed") or "-")],
                  "log": r.get("log", [])}
            if self.scroll:                      # scroll back through the saved log
                n = len(st["log"])
                end = max(devscreen.TAIL, n - self.scroll)
                st["log"] = st["log"][:end]
            devscreen.render(ctx, st)
        else:
            ctx.rgb(0, 0, 0).rectangle(-120, -120, 240, 240).fill()
            self.text(ctx, "History (CONFIRM clears)", 0, -88, 15)
            rows = self.history[::-1][self.scroll:self.scroll + 9]
            for i, row in enumerate(rows):
                level = row.split(" ")[1] if " " in row else "idle"
                ctx.rgb(*devscreen.COLOURS.get(level, devscreen.GREY))
                ctx.font_size = 12
                ctx.text_align = ctx.LEFT
                y = -62 + 17 * i
                ctx.move_to(-96, y).text(devscreen.fit(row, y, 12, -96, "l"))

    def text(self, ctx, s, x, y, size):
        ctx.font_size = size
        ctx.text_align = ctx.CENTER
        ctx.text_baseline = ctx.MIDDLE
        ctx.rgb(1, 1, 1).move_to(x, y).text(s)


__app_export__ = DevScreenApp
