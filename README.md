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

## Real-footage reels (preferred style from 2026-12-25)
The owner rejected the 3D videos as cartoonish. Use real footage, a female voice (Kokoro af_bella) and at least 20 s.
    pip install --break-system-packages kokoro-onnx soundfile opencv-python-headless pillow numpy
    voice files: kokoro-v1.0.onnx and voices-v1.0.bin from github.com/thewh1teagle/kokoro-onnx releases, model-files-v1.0
    python3 templates/real/make_reel.py spec.json CLIPS_DIR VOICE_DIR out.mp4   (example: templates/real/example_christmas.json)
Clips: Pexels licence. Find pages with WebSearch, get the videos.pexels.com link with WebFetch, download that file. Do not commit raw clips.
Look at every clip before using it: real US trucks, no visible brand as the subject, nobody shown in a bad light.
3D is only for diagrams.

## Daily queue (5 Reels a day)
- The prepare task fills the queue to 5; the posting task publishes one Reel every 4 hours.
- Finished videos live only on the branch `queue`, never on main (they would make the repo too large). `queue` holds queue.json plus the mp4 files that are not posted yet, as ONE commit that is replaced with a forced push. Never force-push any other branch.
- queue.json: {"items":[{"file","topic","kind","caption","source","clips","scores","expires"}]} in posting order. `expires` is an ISO time after which the video must not be posted (news: 30 hours after the article; evergreen: null).
- After posting: the item leaves the queue and goes to history.md on main.
