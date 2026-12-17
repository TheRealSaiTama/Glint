"""Send Windows virtual-desktop hotkeys: new | left | right | close."""
import ctypes
import sys
import time

user32 = ctypes.windll.user32
VK_LWIN, VK_CONTROL, VK_MENU = 0x5B, 0x11, 0x12
KEYUP = 0x0002


def chord(*vks):
    for vk in vks:
        user32.keybd_event(vk, 0, 0, 0)
        time.sleep(0.03)
    for vk in reversed(vks):
        user32.keybd_event(vk, 0, KEYUP, 0)
        time.sleep(0.03)


cmd = sys.argv[1] if len(sys.argv) > 1 else "new"
if cmd == "new":
    chord(VK_LWIN, VK_CONTROL, ord("D"))
elif cmd == "left":
    chord(VK_LWIN, VK_CONTROL, 0x25)
elif cmd == "right":
    chord(VK_LWIN, VK_CONTROL, 0x27)
elif cmd == "close":
    chord(VK_LWIN, VK_CONTROL, 0xF4)
time.sleep(1.2)
fg = user32.GetForegroundWindow()
buf = ctypes.create_unicode_buffer(300)
user32.GetWindowTextW(fg, buf, 300)
print(f"vdesk {cmd} -> foreground={buf.value!r}")
