"""Dev Screen: show what a script is doing on the Tildagon's screen and LEDs.

While a script runs from a computer (mpremote run/exec), the badge's normal screen
stops and just freezes. Import this and the badge shows what is going on instead:

    import devscreen as ds
    ds.status("Copying", "file 2 of 5")         # title + up to 3 lines
    ds.progress(done, total, "slug.bin")         # progress bar
    ds.log("connected")                          # a line in the log tail (and the record)
    with ds.task("my test"):                     # running screen, elapsed time, LEDs blue;
        ...                                      # an exception -> red screen with the
                                                 # error and traceback, LEDs red, re-raised
    ds.run_file("/test.py")                      # a whole script as a task, print() shown too

Each task leaves a record in /devscreen_records/last.json and history.txt, which the
Dev Screen app shows once the badge's system is back. Redraws are throttled
(MIN_MS), so it is cheap inside loops. Off the badge, or if drawing fails, it does
nothing and never raises.

License: MIT
"""
import sys, time, json

try:
    import display
except ImportError:
    display = None

MIN_MS = 200                 # least time between ordinary redraws
TAIL = 4                     # log lines on screen
KEEP = 40                    # log lines kept for the record
DIR = "/devscreen_records"   # not /devscreen: MicroPython would import a folder of
                             # that name in place of devscreen.py
HISTORY = 20                 # runs kept in history.txt

COLOURS = {
    "run": (0.25, 0.55, 1.0),
    "ok": (0.2, 0.95, 0.4),
    "warn": (1.0, 0.75, 0.15),
    "error": (1.0, 0.3, 0.3),
    "idle": (0.6, 0.6, 0.66),
}
WHITE = (1, 1, 1)
GREY = (0.6, 0.6, 0.66)
DIM = (0.18, 0.18, 0.24)

_state = {
    "title": "", "lines": [], "frac": None, "label": "", "level": "idle",
    "log": [], "task": None, "t0": None, "last": None,
}


def fit(s, y, size, x=0, align="c"):
    """Shorten s so it stays inside the round screen at height y (radius 120, 4 px spare).
    Text width is about 0.55 x font size a character."""
    s = str(s)
    h = abs(y) + size * 0.5
    if h >= 116:
        return ""
    half = (116 * 116 - h * h) ** 0.5
    width = 2 * half if align == "c" else half - x
    room = int(width / (size * 0.55))
    return s if len(s) <= room else s[:max(room - 2, 1)] + ".."


# --- public ---

def status(title, *lines, level=None, force=False):
    _state["title"] = str(title)
    _state["lines"] = [str(x) for x in lines[:3]]
    if level:
        _state["level"] = level
    _draw(force)


def progress(done, total, label=""):
    _state["frac"] = (done / total) if total else 0.0
    _state["label"] = str(label)
    _draw(done >= total)


def done_progress():
    _state["frac"] = None
    _state["label"] = ""


def log(*parts):
    msg = " ".join(str(p) for p in parts)
    _state["log"].append(msg)
    del _state["log"][:-KEEP]
    _draw(False)


def ok(msg="done"):
    _finish("ok", msg)


def warn(msg):
    _state["level"] = "warn"
    log(msg)
    _draw(True)


def fail(msg):
    _finish("error", msg)


def leds(rgb):
    """All 12 front LEDs to rgb (0..255 each); None turns them off."""
    try:
        import tildagonos
        for i in range(1, 13):
            tildagonos.leds[i] = rgb or (0, 0, 0)
        tildagonos.leds.write()
    except Exception:
        pass


class task:
    """with task("name"): ... - see the module docstring."""

    def __init__(self, name, reraise=True):
        self.name = str(name)
        self.reraise = reraise

    def __enter__(self):
        _state.update(task=self.name, t0=time.ticks_ms(), level="run", frac=None, label="", log=[])
        _state["title"] = self.name
        _state["lines"] = ["running"]
        leds((0, 0, 40))
        _draw(True)
        return self

    def __exit__(self, kind, err, tb):
        if err is None:
            _finish("ok", _state["lines"][0] if _state["lines"] and _state["lines"][0] != "running" else "done")
            return False
        if kind is KeyboardInterrupt:
            _finish("warn", "interrupted")
        else:
            _state["log"].extend(_traceback(err))
            del _state["log"][:-KEEP]
            _finish("error", "%s: %s" % (type(err).__name__, err))
        return not self.reraise


def run_file(path, show_print=True):
    """Run a script as a task; with show_print, print() also goes to the log tail."""
    with open(path) as f:
        source = f.read()
    name = path.rsplit("/", 1)[-1]
    restore = tee_print() if show_print else None
    try:
        with task(name):
            exec(source, {"__name__": "__main__", "__file__": path})
    finally:
        if restore:
            restore()


def tee_print():
    """Mirror print() into the log tail. Returns a function that puts print back."""
    try:
        import builtins
    except ImportError:
        return None
    original = builtins.print

    def printer(*args, **kwargs):
        original(*args, **kwargs)
        sep = kwargs.get("sep", " ")
        log(sep.join(str(a) for a in args))

    try:
        builtins.print = printer
    except Exception:
        return None

    def restore():
        builtins.print = original
    return restore


# --- inside ---

def _elapsed():
    t0 = _state["t0"]
    if t0 is None:
        return ""
    s = time.ticks_diff(time.ticks_ms(), t0) // 1000
    return "%d:%02d" % (s // 60, s % 60)


def _traceback(err):
    try:
        import io
        buf = io.StringIO()
        sys.print_exception(err, buf)
        lines = [ln.strip() for ln in buf.getvalue().split("\n") if ln.strip()]
        return lines[-6:]
    except Exception:
        return []


def _finish(level, msg):
    _state["level"] = level
    _state["lines"] = [str(msg)]
    _state["frac"] = None
    leds({"ok": (0, 40, 0), "warn": (40, 25, 0), "error": (60, 0, 0)}.get(level))
    _draw(True)
    _save(level, msg)
    _state["t0"] = None


def _save(level, msg):
    if _state["task"] is None:
        return
    record = {"name": _state["task"], "level": level, "msg": str(msg),
              "elapsed": _elapsed(), "log": _state["log"][-KEEP:]}
    try:
        import os
        try:
            os.mkdir(DIR)
        except OSError:
            pass
        with open(DIR + "/last.json", "w") as f:
            json.dump(record, f)
        try:
            with open(DIR + "/history.txt") as f:
                old = f.read().split("\n")
        except OSError:
            old = []
        line = "%s %s %s %s" % (record["elapsed"] or "-", level, record["name"], record["msg"])
        old = [ln for ln in old if ln][-(HISTORY - 1):] + [line.replace("\n", " ")]
        with open(DIR + "/history.txt", "w") as f:
            f.write("\n".join(old) + "\n")
    except Exception:
        pass


def _draw(force):
    now = time.ticks_ms()
    last = _state["last"]
    if not force and last is not None and time.ticks_diff(now, last) < MIN_MS:
        return
    _state["last"] = now
    if display is None:
        return
    try:
        ctx = display.get_ctx()
        render(ctx, _state, _elapsed())
        display.end_frame(ctx)
    except Exception:
        pass


def render(ctx, st, elapsed=""):
    """Draw a state dict (as _state, or a saved record) - also used by the app."""
    colour = COLOURS.get(st.get("level", "idle"), GREY)
    ctx.rgb(0, 0, 0).rectangle(-120, -120, 240, 240).fill()
    ctx.rgb(*colour).rectangle(-120, -120, 240, 46).fill()
    ctx.text_align = ctx.CENTER
    ctx.text_baseline = ctx.MIDDLE
    ctx.font_size = 20
    ctx.rgb(0, 0, 0).move_to(0, -88).text(fit(st.get("title", ""), -88, 20))
    if elapsed:
        ctx.font_size = 13
        ctx.move_to(0, -68).text(elapsed)
    ctx.font_size = 16
    y = -50
    for i, line in enumerate(st.get("lines", [])[:3]):
        ctx.rgb(*(colour if i == 0 else WHITE)).move_to(0, y).text(fit(line, y, 16))
        y += 20
    if st.get("frac") is not None:
        frac = max(0.0, min(1.0, st["frac"]))
        ctx.rgb(*DIM).rectangle(-85, 2, 170, 10).fill()
        ctx.rgb(*colour).rectangle(-85, 2, 170 * frac, 10).fill()
        ctx.font_size = 12
        ctx.rgb(*GREY).move_to(0, 22).text(fit(("%s %d%%" % (st.get("label", ""), int(frac * 100))).strip(), 22, 12))
    # Log tail, centred and kept inside the round screen: the lower the line, the
    # narrower the screen, so the fewer characters it gets.
    ctx.font_size = 12
    tail = st.get("log", [])[-TAIL:]
    y = 36
    for line in tail:
        ctx.rgb(*GREY).move_to(0, y).text(fit(line, y, 12))
        y += 15
