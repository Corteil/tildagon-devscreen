# Dev Screen for the Tildagon

While a script runs on the badge from a computer (`mpremote run` / `exec`), the badge's
normal screen stops and freezes. `devscreen.py` puts what the script is doing on the
screen and LEDs instead, and the **Dev Screen** app shows the last run afterwards.

## In a script

```python
import devscreen as ds
with ds.task("copy test"):              # blue header, timer, LEDs blue
    ds.log("connected")                 # line in the log tail
    for i in range(n):
        ds.progress(i + 1, n, "data.bin")
    ds.status("copy test", "sent 5 files")
# ends green (LEDs green); an exception ends red with the error and traceback
# (LEDs red) and is raised again; Ctrl-C ends amber.
```

Also `ds.warn(msg)`, `ds.ok(msg)`, `ds.fail(msg)`, `ds.leds((r, g, b))`,
`ds.tee_print()` (print() also goes to the screen). Redraws are throttled to every
200 ms, so it can sit inside fast loops. Off the badge it does nothing.

## From the Pi

```
tools/devrun.sh /dev/serial/by-id/usb-...-if00 my_test.py
```

copies `devscreen.py` and the script to the badge and runs the script as a task, with
its print() output on the badge screen as well as here.

Try it: `tools/devrun.sh PORT examples/demo.py`.

## The app

Copy the folder (`app.py`, `devscreen.py`, `tildagon.toml`, `metadata.json`) to
`/apps/devscreen/`. LEFT/RIGHT: Last run / History; UP/DOWN scroll; CONFIRM on History
clears it; CANCEL exits. Records live in `/devscreen/last.json` and `history.txt`.

## Test

`python3 tools/test_devscreen.py [out_dir]` runs the library and app on a PC and draws
the screens to PNGs.
