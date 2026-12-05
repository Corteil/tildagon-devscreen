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

### `tools/badge`: the everyday helper

Name your badges once in `~/.config/tildagon/badges`, one per line:

```
dev   /dev/serial/by-id/usb-Electromagnetic_Field_TiLDAGON_xxxxxxxxxxxx0000-if00
stock /dev/serial/by-id/usb-Electromagnetic_Field_TiLDAGON_yyyyyyyyyyyy0000-if00
```

then (link it into your PATH, e.g. `ln -s $PWD/tools/badge ~/.local/bin/badge`):

```
badge dev run my_test.py helper.py lib.py   # helpers copied, old copies forgotten, script
                                            # run with Dev Screen showing it on the badge
badge dev cp app.py:/apps/myapp/app.py      # copy files
badge dev exec "import os; print(os.listdir())"
badge dev wait                              # until it answers
badge dev reset
badge list
```

Each command waits for the badge first. If it doesn't answer, the USB device is reset
(`usbreset 16d0:120e` through `sudo -n`, so allow that without a password, or it just
keeps waiting) and it tries again, for up to `BADGE_WAIT` seconds (60).

## The app

Copy the folder (`app.py`, `devscreen.py`, `tildagon.toml`, `metadata.json`) to
`/apps/devscreen/`. LEFT/RIGHT: Last run / History; UP/DOWN scroll; CONFIRM on History
clears it; CANCEL exits. Records live in `/devscreen_records/last.json` and `history.txt`.

## Test

`python3 tools/test_devscreen.py [out_dir]` runs the library and app on a PC and draws
the screens to PNGs.
