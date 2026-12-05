# PC test of devscreen.py and the viewer app, drawing to PNGs with PIL.
#   python3 tools/test_devscreen.py [out_dir]
import sys, os, types, time, tempfile, json, builtins
from PIL import Image, ImageDraw, ImageFont

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
out = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp()
time.ticks_ms = lambda: int(time.monotonic() * 1000)
time.ticks_diff = lambda a, b: a - b
def print_exception(e, f):
    import traceback
    f.write("".join(traceback.format_exception(type(e), e, e.__traceback__)))
sys.print_exception = print_exception

class PilCtx:
    LEFT, CENTER, MIDDLE = "l", "c", "m"
    def __init__(self):
        self.im = Image.new("RGB", (240, 240)); self.d = ImageDraw.Draw(self.im)
        self.c = (255, 255, 255); self.font_size = 16; self.text_align = "c"; self.text_baseline = "m"; self.pos = (0, 0)
    def rgb(self, r, g, b): self.c = (int(r * 255), int(g * 255), int(b * 255)); return self
    def rectangle(self, x, y, w, h): self._rect = (x + 120, y + 120, x + 120 + w, y + 120 + h); return self
    def fill(self):
        if self._rect[2] > self._rect[0]: self.d.rectangle(self._rect, fill=self.c)
        return self
    def move_to(self, x, y): self.pos = (x + 120, y + 120); return self
    def text(self, s):
        try: font = ImageFont.truetype("DejaVuSans.ttf", int(self.font_size * 0.8))
        except OSError: font = ImageFont.load_default()
        w = self.d.textlength(s, font=font)
        x = self.pos[0] - (w / 2 if self.text_align == "c" else 0)
        self.d.text((x, self.pos[1]), s, fill=self.c, font=font, anchor="lm"); return self
    def save(self, name):
        mask = Image.new("L", (240, 240), 0); ImageDraw.Draw(mask).ellipse((0, 0, 239, 239), fill=255)
        bg = Image.new("RGB", (240, 240), (40, 40, 40)); bg.paste(self.im, (0, 0), mask)
        bg.resize((480, 480)).save(os.path.join(out, name))

frames = []
display = types.ModuleType("display")
display.get_ctx = lambda: PilCtx()
display.end_frame = lambda ctx: frames.append(ctx)
sys.modules["display"] = display
sys.path.insert(0, root)
import devscreen as ds
ds.DIR = tempfile.mkdtemp() + "/devscreen"

# 1. a task with progress and log lines
with ds.task("copy test"):
    ds.log("connected over J8")
    for i in range(0, 101, 25):
        ds.progress(i, 100, "slug.bin")
    ds.status("copy test", "sent 5 files", force=True)
frames[-1].save("devscreen_ok.png")
rec = json.load(open(ds.DIR + "/last.json"))
assert rec["level"] == "ok" and rec["name"] == "copy test" and "connected over J8" in rec["log"], rec

# 2. a task that raises: red screen, traceback in the log, re-raised
try:
    with ds.task("bad test"):
        print("about to fail")
        {}["missing"]
except KeyError:
    pass
else:
    raise AssertionError("not re-raised")
frames[-1].save("devscreen_error.png")
rec = json.load(open(ds.DIR + "/last.json"))
assert rec["level"] == "error" and "KeyError" in rec["msg"], rec

# 3. run_file mirrors print()
script = os.path.join(tempfile.mkdtemp(), "hello.py")
open(script, "w").write("for i in range(3):\n    print('step', i)\n")
real_print = builtins.print
ds.run_file(script)
assert builtins.print is real_print, "print not restored"
rec = json.load(open(ds.DIR + "/last.json"))
assert rec["name"] == "hello.py" and "step 2" in rec["log"] and rec["level"] == "ok", rec
hist = open(ds.DIR + "/history.txt").read().strip().split("\n")
assert len(hist) == 3 and " error bad test" in hist[1], hist

# 4. the viewer app
class Btn:
    def __init__(self): self.down = set()
    def pressed(self, b): return b in self.down
    def clear(self): self.down = set()
B = Btn()
appm = types.ModuleType("app")
class App:
    def __init__(self): pass
    def terminate(self): self.terminated = True
appm.App = App
sys.modules["app"] = appm
tok = types.ModuleType("app_components.tokens"); tok.clear_background = lambda ctx: None
sys.modules["app_components"] = types.ModuleType("app_components"); sys.modules["app_components.tokens"] = tok
inp = types.ModuleType("events.input"); inp.BUTTON_TYPES = {k: k for k in ("UP", "DOWN", "LEFT", "RIGHT", "CONFIRM", "CANCEL")}
inp.Buttons = lambda a: B
sys.modules["events"] = types.ModuleType("events"); sys.modules["events.input"] = inp
pkg = types.ModuleType("devscreen_app"); pkg.__path__ = [root]; sys.modules["devscreen_app"] = pkg
sys.modules["devscreen_app.devscreen"] = ds
import importlib
appmod = importlib.import_module("devscreen_app.app")
a = appmod.DevScreenApp()
c = PilCtx(); a.draw(c); c.save("app_last_run.png")
B.down = {"RIGHT"}; a.update(16)
c = PilCtx(); a.draw(c); c.save("app_history.png")
B.down = {"CANCEL"}; a.update(16)
assert getattr(a, "terminated", False)
print("devscreen tests pass; pictures in", out)
