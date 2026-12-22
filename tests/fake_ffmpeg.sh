#!/bin/sh
# Stands in for FFmpeg in the tests. FAKE_FFMPEG picks what it does.
for file; do :; done
case "$FAKE_FFMPEG" in
busy)
    echo "[video4linux2,v4l2 @ 0x1] ioctl(VIDIOC_STREAMON): Device or resource busy" >&2
    echo "Error opening input files: Device or resource busy" >&2
    exit 240 ;;
no_picture) trap 'exit 255' INT ;;
stubborn) trap '' INT ;;
*) trap 'echo end >> "$file"; exit 255' INT ;;
esac
echo "frame=0"
echo "out_time_us=N/A"
if [ "$FAKE_FFMPEG" != no_picture ]; then
    echo picture > "$file"
    echo "frame=30"
    echo "out_time_us=65000000"
fi
if [ "$FAKE_FFMPEG" = unplugged ]; then
    echo "[in#0 @ 0x1] Error during demuxing: No such device" >&2
    exit 0
fi
while :; do sleep 0.05; done
