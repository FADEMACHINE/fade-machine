# MACtion Buzz Reels

Animated story Reels for Instagram @maction_buzz. Separate from the Streamlit app: nothing here is imported by it.

## Goal

Long term, earn money from views. So every video is original (our own animation, script and voices, never game footage), and each one should be good enough to stand alone.

- Aim for **61-75 seconds**. TikTok only pays on videos of at least a minute.
- No two videos should feel like the same template: new story, new scenes, new jokes. YouTube can refuse to monetize repetitive content.
- At most about one post a day.

## House style (the owner likes this; keep it)

- Two original cartoon hosts: the Coach (over-dramatic, over-explains everything) and Rook (deadpan sidekick who asks what the viewer is thinking).
- Real games told as over-the-top lore: feuds, curses, ghosts, final bosses. One central idea per video, a running joke, and a callback at the end.
- Hook in the first sentence. End on a question for the comments.
- **The drama can be ridiculous; the facts can't.** Every score, date, record and quote comes from ESPN or a named news report. No arrests, injuries as jokes, or real people's likenesses.
- Team names and colours only, no logos. Black, white, red `#e10600`, yellow for emphasis.
- Voices should sound natural and conversational. The first five used the free Kokoro voices; the owner wants more natural ones from here on.

## Sports

Football now, college basketball next (MAC first, then national stories, then March).

## Making one

Setup (once): `npm i @fontsource/anton @fontsource/barlow-condensed`, `pip install kokoro-onnx soundfile numpy`, and put `kokoro-v1.0.onnx` and `voices-v1.0.bin` from the kokoro-onnx GitHub release in `voice/` as `model.onnx` and `voices.bin`. Needs Playwright and ffmpeg.

1. Write `scripts/<name>.json`: each line is `[speaker C or R, words, scene, mood]`. Scenes live in `SC` in `lore.js`; team colours in `T`.
2. `python say.py scripts/<name>.json` records the voices and writes `timing.json`.
3. `node render.js still` draws one frame per scene to check.
4. `./make.sh <reel-id>` renders `out/<reel-id>.mp4`.
