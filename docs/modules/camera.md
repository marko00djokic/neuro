# camera (`capture/camera.py`)

Records the camera to a file with FFmpeg as a separate process. Does not import Textual.

## Interface
- `Camera(CameraConfig)`: one recording at a time
- `start()`, `stop()`, `poll()`: never wait for FFmpeg; each returns `Log` events for the log panel
- `close()`: stops and waits until the file is finished, at most about 10 seconds. `cli.py` calls it after the UI has ended.
- `state`: `OFF`, `STARTING` (no picture yet), `RECORDING`, `STOPPING`; `seconds`: length so far

The UI calls `poll()` on every tick and shows `● REC 01:05` or `● CAMERA starting` in the status line whenever the state is not `OFF`. The indicator is temporarily off: its line in `StatusBar.show` (`ui/panels.py`) and its checks in `tests/test_camera.py` are commented out.

## Behavior worth knowing
- FFmpeg is stopped with SIGINT, which makes it finish the file. It then exits with 255, so the exit code alone does not mean failure.
- FFmpeg runs in its own session, so Ctrl+C or a closed window reaches only `neuro`.
- The kernel sends SIGINT to FFmpeg if `neuro` is killed (`PR_SET_PDEATHSIG`). Otherwise the camera would stay on. The signal is tied to the thread that called `start()`; call it from the main thread.
- Files are Matroska: they stay playable even if FFmpeg itself is killed.
- Two threads read FFmpeg's output. Without them it would block on a full pipe.
- No sound is recorded.

## Development machine
- `/dev/video0` is the color camera, `/dev/video2` the infrared one (gray, 640x360). `video1` and `video3` carry no picture.
- 720p at 30 fps needs `mjpeg`; raw `yuyv422` gives 10 fps. In a dark room the camera itself drops to about 7 fps.
- On a noisy 720p test clip, `ultrafast` took about half the CPU time of `veryfast` for about the same file size.

## Tests
`tests/fake_ffmpeg.sh` replaces FFmpeg in every test, so tests never turn on the real camera.
