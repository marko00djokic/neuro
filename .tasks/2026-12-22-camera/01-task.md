# Camera recording

Status: done
Issue: #31 (auto-stop), #32 (camera)

## Goal
The user can record the camera to a video file while the simulation runs. The default auto-stop goes from 10 minutes to 5 hours.

## Scope
Phase 5b of `docs/ROADMAP.md`. Not included: screen recording, sound, camera picture inside the app.

## Acceptance criteria
- [x] `camera` and `camera stop` control the recording; `--camera` and `camera.autostart` start it with the app
- [x] An indicator is visible the whole time the camera is on
- [x] Dialog, timer, signals and a closed window all finish the file
- [x] The camera goes off even if `neuro` is killed
- [x] Missing FFmpeg, a busy camera and an unplugged one give a clear message
- [x] A recording from the real camera plays
- [x] `neuro` stops by itself after 5 hours by default
