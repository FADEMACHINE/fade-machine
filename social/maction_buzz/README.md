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
- **Open cold on a huge on-screen hook, mid-argument** (the owner asked for this on Dec 28, 2026). Start with the `hook:` scene in `lore.js` and a line from the middle of the story, readable with the sound off from the first frame, then go back to the beginning. The top bar carries the hook too, not a label like "The CFP group chat".
- The hosts tell the story. The owner turned down having the teams talk instead.
- End on a question for the comments.
- **The drama can be ridiculous; the facts can't.** Every score, date, record and quote comes from ESPN or a named news report. No arrests, injuries as jokes, or real people's likenesses.
- Team names and colours only, no logos. Black, white, red `#e10600`, yellow for emphasis.
- Voices should sound natural and conversational. The first five Reels used the free Kokoro voices. From the Ohio bowl Reel on, the owner picked vidIQ's **George** (Coach) and **Chris** (Rook), made with `vidiq_voiceover_generate` `dialogue` (1 credit per 100 characters).
- The owner likes these characters, but if the videos don't get enough views, change the characters. Compare views before deciding, and keep the storytelling.

## Sports

Football now, college basketball next (MAC first, then national stories, then March).

## Making one

Setup (once): `npm i @fontsource/anton @fontsource/barlow-condensed`, `pip install kokoro-onnx soundfile numpy`, and put `kokoro-v1.0.onnx` and `voices-v1.0.bin` from the kokoro-onnx GitHub release in `voice/` as `model.onnx` and `voices.bin`. Needs Playwright and ffmpeg.

1. Write `scripts/<name>.json`: each line is `[speaker C or R, words, scene, mood]`. Scenes live in `SC` in `lore.js`; team colours in `T`. Extra scenes for one Reel go in their own `scenes_*.js`, loaded by `lore.html`. With `sync.py`, `@word` in a scene name becomes the moment that word is spoken.
2. Voices, either way (both write `vo/` and `timing.json`):
   - **Natural voices (use this; the owner wants every video to sound human, never robotic):** write it the way people talk (contractions, interruptions, tags like `[laughs]`), under 1,000 characters. Claim the free daily vidIQ credits, make one `dialogue` with George and Chris and `output: url_and_audio`, then `python asr_words.py voice.mp3` and `python sync_natural.py <reel-id> voice.mp3 scripts/<name>.json voice.mp3.words.json`. No speed-up. See `scripts/2027-01-cfp-recaps-natural.json`.
   - Older way: make the dialogue with vidIQ, download the MP3 from `assets.vidiq.com`, save the result's turn timings as `[[start, duration], ...]`, then `mkdir -p vo && python sync.py <reel-id> voice.mp3 scripts/<name>.json turns.json`.
   - Better sync, and no blocked download: run `vidiq_edit_media` on the voiceover link twice (1 credit each), `extract_audio` as wav and `transcribe_media` for real word times, then `python sync_words.py <reel-id> voice.wav scripts/<name>.json scripts/<name>.words.txt`. It speeds speech up less (1.06x), so it sounds more natural.
   - Free voices: `python say.py scripts/<name>.json 1.1` (the number is the talking speed). It also understands `@word`, and each line can end with `{"fx": "boing@word", "gap": 0.3}`: a meme sound from `sfx/` on that word, and a pause after the line. Mood `zoom` is the freeze-zoom on Rook. See `scripts/2027-01-cfp-quarterfinal-recaps.json`.
3. `node render.js still` draws one frame per scene to check.
4. `./make.sh <reel-id>` renders `out/<reel-id>.mp4`.
