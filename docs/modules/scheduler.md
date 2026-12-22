# scheduler (`core/scheduler.py`, `core/countdown.py`)

Decides which segments run and collects their events. Has no clock; the UI passes elapsed time.

## Interface
- `Scheduler(config, registry)`: `registry` is `segments.SEGMENTS`, or fakes in tests
- `tick(dt) -> list[Event]`: background events first, then the main segment's
- `current`: name of the main segment, or `None` when none is enabled
- `run`: grows with every main segment; the UI compares it to notice a change, also when a segment follows itself
- `Countdown(duration)`: `tick(dt)`, `elapsed`, `remaining` (`None` = no limit), `expired`

## Behavior worth knowing
- `duration` is real time. `speed` multiplies the `dt` a segment sees, not how long it stays on screen.
- A tick that crosses the end of a segment is split, so the old one gets its last moment and the new one the rest.
- Every instance has its own random generator, seeded by app seed, name and creation number. A change in one segment does not alter the others.
- The same seed gives the same show only for the same ticks. On screen, ticks vary by milliseconds, so two runs are alike but not identical to the frame.
