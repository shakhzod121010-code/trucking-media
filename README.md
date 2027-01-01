# trucking-media
Reels for Instagram @trucking_news_today. Everything here is public.

## Useful Reels only (REQUIRED from 2026-12-29, wins over every section below)
Owner: "Stop posting videos like that. This is not good video for truck drivers. Only upload useful things for drivers, commercial motor carriers and working drivers, so that they benefit while watching."
- Every Reel gives a working driver, owner-operator, dispatcher or small carrier something to DO that saves money, time, a violation, a breakdown or a claim, or keeps them safe. No comedy, dogs, kids, slang, talking objects, what-if stories or trivia.
- Benefit line first: "After this video, a driver will ____ and it saves/prevents ____." Vague = drop it.
- The screen teaches: numbered steps, checklist, big numbers, simple diagram, source line. Readable without sound. Checklist Reels end with "Save this".
- Builder: `python3 templates/useful/build.py spec.json CLIPS_DIR VOICE_DIR out.mp4`. Model specs: templates/useful/examples/{medcard,brakes,breakeven,detention}.json. Real footage on top, spoken words in the band, a teaching panel below.
- Panel types: steps (numbered list, `on` = step lit now, `at` = appear times), big (one number), table, calc (rows and a total), flow (chain with a broken link), card (document mock, always marked EXAMPLE, with a stamp), msg (text message to copy), time (timeline with money), axles (10 brakes from above), push (brake stroke). Times: seconds, or "s2+0.5" = 0.5 s after sentence 2 starts. Add a new panel type when a topic needs its own diagram.
- Footage rule: check full-size frames for company names, DOT numbers and plates (truck doors, trailers) and swap or blur them. Never use one clip in two videos of the same day. Brake limits: say "Type 30 long stroke" and "standard 20/24", because long-stroke 20/24 chambers differ.
- 30-45 seconds. Give each video of a day its own accent colour, topic group and panel mix. US trucks only: the blue cab-over in Pexels 66850xx is European, show only its cab interior or the mechanic, never its front.
- Already made on 2026-12-29, do not repeat for 60 days: paper medical card, brake stroke, cost per mile / break-even rate, detention pay, IFTA renewal, revoked ELDs.

### Tags, search and views (owner's request 2027-01-01: fitting tags on every video, more and better views)
- Exactly 5 hashtags, at the end of the caption (Instagram's limit is 5; never more, never extra tags in a comment). Order: 2 for the exact topic (#personalconveyance, #dataqs, #detentionpay, #form2290, #splitsleeper), 2 for the theme (#hoursofservice, #dotinspection, #freightbroker, #truckmaintenance, #iftafuel), 1 for the people (#truckdriver, #owneroperator, #cdldriver, #dispatcher). Each tag must fit what the video shows. No #fyp, #viral, #explore, #reels, #trending. Do not use the same five on two videos in a row.
- Search words do more than tags: put the exact phrase a driver would type (for example "split sleeper berth") in the first 80 characters of the caption, in the spoken first line and in the on-screen title.
- First 3 seconds: the hook is readable at once, with the number or risk in large text, over a bright, moving, close truck shot. The first frame is also the cover in the profile, so it must explain the topic alone.
- Aim for 25-35 seconds. Change the picture every 2-4 seconds. Cut every line that repeats another one; viewers who watch to the end count most.
- Give a reason to send it: name who needs it ("Send this to a new owner-operator") and, when natural, one real question that drivers can answer from experience. No begging for likes.

### Owner confirmed the model (2026-12-29)
"If videos like these are posted it is better. Think this way, and post videos like these every day." The model is the six Reels of 2026-12-29 (IFTA, medical card, revoked ELDs, break-even, brakes, detention). Every daily run makes this kind, nothing else.
### How to think of a topic
1. Start from a driver's bad day: parked by an inspector, a load that paid nothing, a missed deadline, a broker who does not answer, a breakdown at night. Pick the problem, then the steps that prevent or fix it.
2. Check the calendar and news first: a deadline or rule in the next 45 days beats an evergreen topic.
3. Say one new thing: a number, limit, phone number, form name or exact sentence the driver can use.
4. The five of a day mix: a deadline or rule, money, equipment or inspection, paperwork or hours, safety or fraud.
Idea bank (check the source and history.md first, delete a line when it is made): UCR 2027 registration; annual Clearinghouse query for small fleets; 8/2 and 7/3 split sleeper worked example; 30-minute break, what counts; paper logs when the ELD fails, the 8-day rule; tire tread and pressure limits; working load limit, how many straps; 5th wheel and coupling check; diesel gelling, before and after; tire chain rules by state; stopping in black ice; double-brokering warning signs; checking a broker's authority and bond; rate confirmation traps; lumper receipts; fuel cost per mile by speed; IFTA fuel receipt rules; what to do in the first 10 minutes after a crash; annual inspection paper; bypass and weigh station rules; parking plan before the 14th hour.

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

## RETIRED, DO NOT USE: entertainment formats (2026-12-27 to 12-28, rejected by the owner)
The owner rejected the reels of 12-25..12-27: they all looked alike (same drone shots of trucks, same captions, same music) and only gave information. Every Reel now needs an idea people would send to a friend, and its own world.
    python3 templates/formats/build.py spec.json CLIPS_DIR VOICE_DIR out.mp4     (examples: templates/formats/examples/*.json)
Styles, each with its own font, colour grade, layout and music:
- western  = comedy / quiz / slang (examples/slang.json)
- split    = two halves, "you vs him" comparisons (office.json)
- fruit    = a thing or product tells its own journey (orange.json)
- dog      = warm humour, framed pictures with a card above (dog.json)
- blackout = thriller / "what if" with big red counters (blackout.json)
Rules: the five Reels of a day use five DIFFERENT styles and five different kinds of idea. Add a new style to ST in build.py at least twice a week (new font, colours, music). At most 1 of 5 may be plain news or a rule, and it must be told as a story.
Footage: people, animals, food, cities, nature, homes, faces and cab interiors come first; trucks are only part of it. At least 7 different places per Reel. No clip may be used again within 14 days (check history.md), and never two aerial truck shots in one Reel. Retired: 18749847 30116749 29089174 17899033 18372583 18372575 31885444 32536402 33870727 6571503 18380253 35210505.
Finding clips: WebFetch https://www.pexels.com/search/videos/WORD/ lists page links (some words are refused by the site: try another word, do not work around it), then WebFetch the page for the file link.

## Daily queue (5 Reels a day)
- The prepare task fills the queue to 5; the posting task publishes one Reel every 4 hours.
- Finished videos live only on the branch `queue`, never on main (they would make the repo too large). `queue` holds queue.json plus the mp4 files that are not posted yet, as ONE commit that is replaced with a forced push. Never force-push any other branch.
- queue.json: {"items":[{"file","topic","kind","caption","source","clips","scores","expires"}]} in posting order. `expires` is an ISO time after which the video must not be posted (news: 30 hours after the article; evergreen: null).
- After posting: the item leaves the queue and goes to history.md on main.
