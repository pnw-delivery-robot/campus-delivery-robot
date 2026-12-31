## 2026-12-30 (only self-driving waits for the remote stop) · Claude, for Jih · docs/four-pages
Goal: Jih decided the open rule in the four pages: only self-driving waits for the remote stop.
Did: D-036 with three conditions for driving by hand before it: the stop test on blocks, the gamepad only, a marked bridge; the pages, the roadmap's gate, STATUS and `docs/drive-by-hand.md` say the same.
Found on the way, on main of 30 December, with the repo's own rig (simulation only), from full speed until the cart stands: pad gone 0.53 s and 0.23 m, pad frozen 0.62 s and 0.28 m, `hand_drive` or the mux dead 0.63 s and 0.29 m,
keys stop coming 0.78 s and 0.38 m. Two lines were out of date: the wheel program now stops when the safety monitor falls silent, and a key that comes late over Wi-Fi still drives.
Not changed: any program.
