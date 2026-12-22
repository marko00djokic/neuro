# segments (`segments/`)

One class per file. All text and numbers are invented; nothing is read from the machine.

| Segment | Metrics | Other events |
|---|---|---|
| `model_load` | `load.rate`, `load.size`, `load.tensors`, `load.shard` | grid `load.memory`, progress |
| `training` | `train.step`, `train.loss`, `train.lr`, `train.grad_norm` | grid `train.gradients`, progress |
| `inference` | `infer.rate`, `infer.tokens`, `infer.latency`, `infer.context` | grid `infer.attention`, tokens, progress |
| `telemetry` | `gpu.load`, `gpu.vram`, `gpu.temp`, `gpu.power` | |
| `network_log` | | logs only |

`ui/views.py` refers to these names. A name without a view is ignored without an error.

## Tools in `base.py`
- `MainSegment`: implement `play(dt)`; `fraction` is exactly 1.0 on the last tick, for any duration and speed
- `Rhythm`: log lines in bursts and pauses with a configured average
- `Pulse`: something that repeats about every N seconds
- `Segment.pick(options)`: random choice that never takes the same position twice in a row

## Pitfalls
- One tick may cover a whole segment, so produce the opening, the middle and the end in the right order in one call.
- At 120 columns about 45 characters of a log message are visible. Put the important part first.
- `prose.py` fills templates. A phrase has to fit every sentence that uses its slot.
- Use only 10.x addresses and fictional names.
