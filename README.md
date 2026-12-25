# trucking-media
Reels for Instagram @trucking_news_today. Everything here is public.

## Make a video
    pip install --break-system-packages bpy==5.1.2 opencv-python-headless pillow numpy
    OUT=/tmp/work python3 templates/brake/scene.py test   # 5 test frames, look at them first
    OUT=/tmp/work python3 templates/brake/scene.py all    # repeat until it prints DONE 336 (about 10 s a frame on 2 CPU cores)
    OUT=/tmp/work python3 templates/brake/post.py check   # captioned stills in check.jpg
    OUT=/tmp/work python3 templates/brake/post.py render  # truck_brake_3d.mp4
Fonts: Inter Display (paths in templates/base.py).

templates/scene.py = 3D models and choreography, post.py = grade and finishing, base.py = captions and sound.
Copy them to a work folder and change the story; do not repeat a topic listed in history.md.

## Quality gate before posting
- Make a contact sheet of the whole mp4 and look at every tile: nothing blocks the camera, no vehicle passes through another, text is readable and matches the picture.
- Every fact on screen is checked against a named source. Animation is labelled "Animation".
- If it fails and cannot be fixed, do not post.

## Which files are which
- templates/scene.py = the scene render_1080.bat downloads for the owner's GPU. Only change it on main for a video the owner is about to render. Give every new story a new SCENE_ID (old frames are cleared when it changes).
- templates/brake/ = the brake video (scene, post, base), about 10-15 s a frame on 2 CPU cores. Best starting point for cloud runs.
- The no-zone scene takes about 35 s a frame on CPU, so it is GPU only.
- Cloud runs: work in a copy outside templates/ and save finished stories in their own folder under templates/, so templates/scene.py stays as it is.
