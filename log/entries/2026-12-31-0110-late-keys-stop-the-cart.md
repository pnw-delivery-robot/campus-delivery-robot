## 2026-12-31 (late key presses no longer drive) · Claude, for Jih · fix/late-keys-stop-the-cart
Goal: `tools/wasd_teleop.py` through ssh could not tell an old key press from a fresh one. On a pretend link 1.5 s late the cart drove 1.8 s after the hand was off the key; keys saved up in a stall drove it 0.4 s with nobody there.
Did: `tools/late_keys.py`. The program asks the laptop's terminal ESC[5n ten times a second; the answer comes behind the keys, through the same connection. No answer for 0.5 s: stop, and every key but Space and X is thrown
away until all were let go for 0.4 s. It refuses to run inside tmux, screen and mosh, which answer for the laptop. Arrow keys are no longer read as the letters in them: "up" was Shift + A, turn left fast.
Another agent attacked it. Fixed: one press of Esc swallowed the next answer and the keys were off for good; a W behind a row of R drove 0.9 s late; Ctrl-C twice left the terminal without echo; after `su` it did not start; Ctrl-S silenced it.
Evidence: 76 tests, no real Wi-Fi: 30 random links with delays up to 3 s and a program that hangs, no key older than 0.5 s drove; the real program behind a pretend laptop. The old program fails 4 of the 5 of those.
`tests/teleop_quit_check.py` passes with real ROS 2, 12 of 12 with six at once on a busy computer. It failed there before: it pressed W at fixed times, before ROS had connected the test to the program (up to 2 s); now it waits for that.
Not solved: a key that sticks, and a Bluetooth keyboard paired with the Pi (`docs/drive-by-hand.md`).
