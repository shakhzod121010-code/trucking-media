# trucking-media
Reels for Instagram @trucking_news_today. Everything here is public.

## Make a video
    pip install --break-system-packages bpy==5.1.2 opencv-python-headless pillow numpy
    OUT=/tmp/work python3 templates/scene.py test   # 5 test frames, look at them first
    OUT=/tmp/work python3 templates/scene.py all    # repeat until it prints DONE 336 (about 10 s a frame on 2 CPU cores)
    OUT=/tmp/work python3 templates/post.py check   # captioned stills in check.jpg
    OUT=/tmp/work python3 templates/post.py render  # truck_brake_3d.mp4
Fonts: Inter Display (paths in templates/base.py).

templates/scene.py = 3D models and choreography, post.py = grade and finishing, base.py = captions and sound.
Copy them to a work folder and change the story; do not repeat a topic listed in history.md.

## Quality gate before posting
- Make a contact sheet of the whole mp4 and look at every tile: nothing blocks the camera, no vehicle passes through another, text is readable and matches the picture.
- Every fact on screen is checked against a named source. Animation is labelled "Animation".
- If it fails and cannot be fixed, do not post.
