# Result

Delivered: camera recording (`docs/modules/camera.md`) and the 5 hour auto-stop.

Checked with a fake FFmpeg in the tests, and with the real camera and Ubuntu's FFmpeg 6.1.1, unpacked in a temporary folder because installing it needs sudo.

## Not covered
- FFmpeg is not installed on the machine yet: `sudo apt install ffmpeg`.
- Real recordings lasted seconds; a recording of several hours has not been tried.
- An unplugged camera was only simulated.
