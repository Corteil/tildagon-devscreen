import time, devscreen as ds
print("hello from the Pi")
for i in range(21):
    ds.progress(i, 20, "demo data")
    time.sleep_ms(150)
ds.done_progress()
print("counted to 20")
ds.status("demo.py", "all done")
time.sleep(2)
