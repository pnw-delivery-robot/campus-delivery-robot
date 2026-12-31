## 2026-12-31 (late key presses no longer drive) · Claude, for Jih · fix/late-keys-stop-the-cart
Goal: `tools/wasd_teleop.py` through ssh could not tell an old key press from a fresh one. On a pretend link 1.5 s late the cart drove 1.8 s after the hand was off the key; keys saved up in a stall drove it 0.4 s with nobody there.
Did: `tools/late_keys.py`. The program asks the laptop's terminal ESC[5n ten times a second; the answer comes behind the keys, through the same connection. No answer for 0.5 s: stop, and every key but Space and X is thrown
away until all were let go for 0.4 s. It refuses to run inside tmux, screen and mosh, which answer for the laptop. Arrow keys are no longer read as the letters in them: "up" was Shift + A, turn left fast.
Evidence: 56 tests, no real Wi-Fi: 30 random links with delays up to 3 s and a program that hangs, no key older than 0.5 s drove; the real program behind a pretend laptop. The old program fails 4 of the 5 of those.
`tests/teleop_quit_check.py` passes with real ROS 2.
Not solved: a key that sticks, and a Bluetooth keyboard paired with the Pi (`docs/drive-by-hand.md`).
