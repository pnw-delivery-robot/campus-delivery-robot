## 2026-12-30 (which readings the real cart still lacks) · Claude, for Jih · docs/missing-readings
Goal: Jih, 29 Dec: "List every topic the merged stack needs that nothing publishes on real hardware".
Did: `docs/readings-the-cart-needs.md`: each reading, who needs it, how often, what sends it, and where the ready-made drivers for the lidars and curb sensors do not fit our programs. Two wrong lines corrected in `README.md` and `docs/architecture.md`.
Evidence, a cloud computer without a simulator: all four launch files started and every topic without a sender listed; pretend senders switched off one at a time: zero speed after 0.30 to 0.52 s, but never for `/imu` and `/gps`, and with `/odom` never heard the cart drives.
Next: the curb sensors' program (nobody makes one that reads two zones), then the two lidar drivers, which need Jih's yes to install.
