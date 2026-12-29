# Free video pipeline (no vidIQ credits needed) — tested 14 Nov 2026

Reachable from Claude's cloud environment (Rudi allow-listed them): storage.googleapis.com, videos.pexels.com,
api.pexels.com, ai-music-tracks.s3.us-east-1.amazonaws.com, raw.githubusercontent.com / github.com.

## 1. Real-world stock footage (Pixabay, free, key stays in GitHub secret PIXABAY_API_KEY)
Push `requests/<name>.txt` (one search term per line, NEW filename each time). The `fetch-footage` GitHub Action
downloads 3 clips per term into `footage/<term_slug>_N.mp4` plus `footage/<term_slug>.json` (credits: user + page).
Wait ~60-90 s, `git pull`. Clips are 1280x720 landscape; centre-crop to 9:16. Credit Pixabay users in captions.

## 2. Rockstar trailer clips
`vidiq_video_upload` with uploadId 9abda3aa-c5a4-4203-8fd9-a817ce0f0fa2 (free, 0 credits) returns a fresh signed
storage.googleapis.com URL for the Launch Trailer (rz1B4B2yBZY). Download it, then NORMALISE first (its timestamps
are irregular, so seeks land on the wrong shot otherwise):
`ffmpeg -i trailer.mp4 -an -vf fps=30,scale=1920:-2 -c:v libx264 -preset veryfast -crf 18 clean.mp4`
Scene cuts in clean.mp4 (seconds): 2.0 | 6.3 | 9.3 | 11.23 | 13.53 | 14.5 | 20.5 | 25.7 | 27.17 | 28.73 | 32.13.
Verified safe shots (no guns): 0.5-1.9 "The Keys" sign; 3.0-6.2 marina aerial; 13.58-14.43 seaplane/water;
24.6-25.6 sunset skyline (faint logo); 25.78-27.1 Jason & Lucia in car. Avoid 19-21 and 27.2-29 (weapons).
Always check frames (ffmpeg -ss T -i file -frames:v 1) of the final render before posting. Max ~6 s Rockstar footage.


## 2b. More official trailers (added 24 Nov) — GAMEPLAY/ACTION library
Refresh URLs free with vidiq_video_upload uploadId: Trailer 1 = 7cc17356-c6e8-4a30-a566-ca6408051003 (90 s, no letterbox),
Trailer 2 = 8ebf80ea-4e51-4a64-95cc-46a25f72d176 (167 s, letterbox: crop=1920:864:0:108). Normalise like section 2 (t1c/t2c).
Checked safe ACTION shots (no guns): T1 23.4-24.7 speedboat; 27.5-29.0 lowriders/traffic; 32.7-34.0 neon strip cars; 35.8-37.3 bridge aerial;
63.65-64.5 + 66.75-67.6 police chase aerials (Weazel news banner); 65.7-66.6 dirt-bike wheelies; 70.4-72.7 red muscle car; 11-14.4 beach aerial (title text from ~14.6);
29.05-29.9 club; 30.6-32.5 night city aerial; 34.2-35.6 club crowd. T2 29-31.8 only shows the view out of a car window (16 Dec: 32-34 is men talking + a notebook, not driving; use T1 65.7-66.6 + 70.4-72.7 instead); 92.1-93.9 bar dancing (15 Dec: 94.5-95.6 is a body close-up, skip); 96.2-98.4 + 98.55-99.6 Jason & Lucia;
118.0-118.8 car explosion; 138.15-139.0 helicopter; 139.15-140.0 airboat; 140.1-141.8 jet ski jump; 141.9-143.6 motorbike vs plane (7 Dec: T2 ~141.3-141.8 is a bikini close-up on the jet ski — start jet ski at 140.2 and keep it <1.2 s; T2 138.x airboat shot shows a mounted gun-like object — skip); 81.5-83 sunset dock.
AVOID: T1 47.5-50 (police/guns), 68.7-70.3 (masked robbery), 72.8-76.5 (violence); T2 126.7-129.4 (strip club), 111-117, 119.6-125.8.
Example 20 s montage: videos/2026-11-24_gta6-20-seconds-chaos.mp4 (1-2 s cuts, short label per shot, Cyborg Ninja).

- 17 Dec: T1 30.6-31.2 is a man close-up; the night city aerial starts at 31.3. New Pixabay: footage/snow_city_night_1..3 (falling snow), penguins_beach_3 (penguin close-up, put cards at "pos": "bottom").
  At 152 BPM a 2-beat shot is only 0.8 s: plan ~8 beats per 6-word card. Keep the credit line under ~60 characters or it touches the edges.

## 4b. FREE posting (24 Nov): Metricool's free plan is OUT of posts ("You have reached your Metricool account limit").
- YouTube: push yt-uploads/<new>.json (see scripts/yt_upload.py; publishAt in UTC schedules it) -> youtube-upload Action uploads via
  the YouTube Data API (~6 uploads/day quota). Result + video URLs in yt-uploads/done.json. Set privacy with yt-actions/*.json (youtube-videos Action).
- Connected in vidIQ (24 Nov): Instagram @vicecitydropsza platformAccountId 29939135062357285, Facebook Page 1435926122939947, TikTok "Vice City Drops | GTA 6" platformAccountId _0002i1NcO3BxGxBFGHb_kJz2wcj-MU0DTrz.
  TikTok settings (Rudi 24 Nov): privacyLevel PUBLIC_TO_EVERYONE, allowComment true, musicUsageConfirmed true (he accepts TikTok Music Usage Confirmation for all posts).
  WINDSOR IG (7 Dec 2026): @vicecitydropsza re-connected = Windsor instagram account 17841458818578846 (live username vicecitydropsza;
  Windsor's list may still show the stale label 'rudster000'). Check get_data username == vicecitydropsza before any IG action. Never use jaxtech.co.za (17841454574431224).
- 15 Dec: DO NOT dispatch youtube-upload.yml after pushing yt-uploads/*.json. The push DOES trigger it (a run can take a minute to show).
  Doing both uploaded nearly every Short TWICE 7-14 Dec. Push once, wait ~2-3 min, check done.json. Only if
  `gh api repos/jaxtechnology-alt/vicecitydrops-media/actions/workflows/youtube-upload.yml/runs?per_page=3` shows NO run for that commit after 5 min, dispatch once.
- Instagram / TikTok / Facebook: vidIQ social posting (vidiq_social_account_list -> vidiq_social_post_draft_create -> vidiq_social_post_publish),
  free for these platforms, once Rudi has connected the accounts. vidIQ's own YouTube posting is limited to 3/day on the free plan.

## 3. Render
READABILITY (Rudi 24 Nov): card time >= 0.4 s/word + 0.6 s (min 1.8 s, max ~3.5 s); hold one card across several quick cuts.

Text cards: `tools/text_cards.py` (PIL, Poppins-Bold, colours #ff3caa #3cf0ff #ffd65a, outline #120830).
Per scene: `ffmpeg -ss S -t D -i clip -i card.png -filter_complex "[0:v]scale=-2:1920,crop=1080:1920,setsar=1,fps=30[b];[b][1:v]overlay=0:0,format=yuv420p" -an -c:v libx264 -preset veryfast -crf 19 sN.mp4`
Concat (`-f concat -c copy`), add music (download the .wav, `-ss 0..45`, afade in/out, `-shortest`).

## 4. Publish
Copy to `videos/YYYY-MM-DD_<slug>.mp4`, commit, push, then use
`https://raw.githubusercontent.com/jaxtechnology-alt/vicecitydrops-media/main/videos/<file>.mp4` as Metricool media.

Example: videos/2026-11-14_people-on-19-november.mp4 (Pixabay traffic/crowd/office -> trailer shots).

## 5. Keep footage fresh (free) — do this when a run has time, at least twice a week
Clips from only one trailer get repetitive. Import other OFFICIAL Rockstar trailers with `vidiq_video_upload`
(url = YouTube link; free, 0 credits; poll vidiq_job_poll): Trailer 2 https://www.youtube.com/watch?v=VQRLujxTm3c ,
Trailer 1 https://www.youtube.com/watch?v=QdBZY2fkU-0 . Download the returned videoUrl, normalise, run scene
detection (`ffmpeg -i clean.mp4 -vf "select='gt(scene,0.25)',showinfo" -an -f null - 2>&1 | grep -o "pts_time:[0-9.]*"`),
look at a frame from the middle of each shot, and ADD the uploadId plus the safe shot windows (no weapons, no story
spoilers) to section 2 above, then commit. Also save the uploadIds here so later runs can refresh the URLs.

## 6. Strategy
Read STRATEGY.md at the start of every run; the weekly review task keeps it up to date.

## 7. YouTube comment replies (free, YouTube Data API via GitHub Actions)
The `youtube-comments` workflow refreshes `comments/youtube.json` every 3 hours (fields: threadId, videoId, author,
text, published, likes, weReplied). To reply: `git pull`, pick threads with weReplied=false that are genuine,
write `replies/queue-YYYYMMDD-HHMM.json` = [{"parentId": "<threadId>", "text": "<reply>"}], commit, push.
The workflow posts each once and logs results in `replies/done.json` (never re-queue a parentId listed there).
Question comments: queue {"videoId": "<id>", "text": "<question>"} (logged as parentId "video:<id>"). Rudi 29 Dec "keep them engaged":
EVERY run that reads this section (morning + evening) also posts our question comment on each of today's Shorts whose publishAt has passed
(ids in yt-uploads/done.json, question = end_card.question in shorts/<date>_<slug>.json), skipping ids already in replies/done.json,
and answers fans who reply to our replies.
Quota: ~198 replies/day max; keep it under 30 per run. To refresh comments immediately, push any queue file
(even `[]`). Secrets YT_CLIENT_ID / YT_CLIENT_SECRET / YT_REFRESH_TOKEN live only in GitHub.

## 8. Still manual / next free automations (weekly review 15 Nov 2026)
- vidIQ credits are 0 until 14 Dec; vidiq_video_upload (0 credits) still works, so footage rotation (section 5) stays free.
- Instagram + Facebook comment replies: free via Meta Graph API in a GitHub Action (same pattern as section 7) once a
  Page access token is stored as a GitHub secret. Needs Rudi to create a free Meta developer app; not done yet.
- TikTok comment replies: no free official API for this; leave manual.
- Own gameplay clips after launch would be the biggest originality win (Rudi recording on console); upload to footage/rudi/.

## 9. Music (choose per Short — added 21 Nov, Rudi: "include music as you decide")
Pick the track by mood, don't reuse the same track on consecutive Shorts:
- AI track (no credit needed): https://ai-music-tracks.s3.us-east-1.amazonaws.com/e681871f-2c0f-45cf-8a4b-7a09b3a14df0/fd2ea989-63f8-4af2-9615-3d89732ab881.wav (vary start 0-45 s).
- RUDI 24 Nov (later): "use NICE DECENT MUSIC and give the artists credit" -> FIRST CHOICE = NCS (NoCopyrightSounds) tracks in
  music/ncs_*.mp3 (Cradles, Royalty, Mortals, Invincible, Fearless Pt. II, Heroes Tonight, Sky High, On & On, Blank, Let It Go).
  NCS policy: free for independent creators on YouTube (incl. monetised), IG, TikTok, FB; never upload the music on its own.
  ALWAYS paste the "credit" line from music/ncs_<slug>.json into the caption/description. More tracks: push
  music-requests-ncs/<new>.txt with ncs.io track URLs (e.g. https://ncs.io/Royalty; search terms don't work).
  Start at the drop (use loudness: Cradles ~15 s, Royalty ~40 s, Invincible ~15 s, Mortals ~50 s, Fearless2 ~55 s).
- RUDI 24 Nov: the polka/cartoon tracks (Monkeys Spinning Monkeys, Fluffing a Duck, Pixel Peeker Polka, Sneaky Snitch) "were not great" — prefer
  Vice City vibes: synthwave + hip-hop. FIRST CHOICE: Mixkit tracks `music/mixkit_synthwave_*.mp3` and `music/mixkit_hip-hop_*.mp3`
  (Mixkit Stock Music Free License: free for YouTube/social videos, no credit needed; caption "Music: Mixkit (free license)").
  Get more with the `fetch-music-web` Action: push `music-requests-web/<new>.txt` with lines like
  `https://mixkit.co/free-stock-music/tag/synthwave/ 6`. Upbeat MacLeod alternatives: Werq, Cyborg Ninja, Funkorama.
  Start music at a loud section (skip intros, e.g. synthwave_173 at 40 s, hip-hop_260 at 60 s, Werq at 40 s).
- Trailer clean.mp4 has black letterbox bars: crop=1920:960:0:60 before scaling to 9:16. Note: 3.0-4.5 s is actually
  "The Keys" sign; the marina aerial starts ~4.5 s.
- Kevin MacLeod tracks in `music/*.mp3` (CC BY 4.0, fetched by the `fetch-music` Action: push `music-requests/<new>.txt`
  with exact incompetech titles). MUST add the credit line from `music/<slug>.json` to the caption.
  Mood guide: sneaky/funny POV = Sneaky Snitch, Investigations; silly memes = Monkeys Spinning Monkeys, Fluffing a Duck,
  Pixel Peeker Polka; news/facts/tension = Cipher, Volatile Reaction, Hitman, Run Amok; deadpan "waiting" jokes = Local Forecast - Elevator.
- Trending sounds (e.g. "Suzuki") can't be added through Metricool or legally ripped: use our own track; note in the report
  that Rudi may swap the TikTok/IG sound by hand in-app if he wants the trend.
Mix music at about -14 dB under nothing (no voiceover), fade in 0.3 s and out 0.5 s.

## 10. Automation notes (weekly review 6 Dec 2026)
- Biggest gap: the daily content task fires but produced no Short 26 Nov-6 Dec. Free fix proposed again: a GitHub Action watchdog
  (cron ~13:00 SAST) that checks videos/<today>_*.mp4 + yt-uploads/done.json and opens a GitHub issue (emails Rudi) when today has < 3.
  Needs Rudi's OK because it emails him daily on misses. Also free: a one-command renderer (scripts/quick_short.py, JSON of cards + clip
  windows + track -> mp4) so a run can't stall on hand-built ffmpeg chains; build it in a run that has spare time AFTER posting.
- Still manual/blocked: IG analytics + IG comment replies (Windsor sees only jaxtech.co.za — Rudi must add @vicecitydropsza at
  https://onboard.windsor.ai?datasource=instagram); FB comment replies (needs a free Meta app/Page token as GitHub secret); TikTok replies (no free API).

## 11. ONE-COMMAND RENDERER (added 7 Dec 2026) — use this for every Short
`python3 tools/quick_short.py shorts/<date>_<slug>.json --frames /tmp/frames_<slug>`
Input = JSON list of shots (src = footage/*.mp4, a normalised trailer file or an https URL; start; optional crop / beats / zoom_out)
with card text per shot ("hold": true keeps the previous card over the next cut), music + music_start, credit line and end_card question.
Output = 1080x1920 30 fps H.264/AAC: text cards (Poppins, brand colours, emoji stripped on-screen), slow 8 % zoom on every shot,
cuts on the music beat (tempo detected from the track), music faded + loudness-normalised to -14 LUFS, last ~2 s = "FOLLOW for daily
GTA 6 drops" + question over a blurred background. It prints the timeline and WARNs when a card is shorter than 0.4 s/word + 0.6 s or
the Short is outside 12-22 s: add beats or shots until there are no warnings. Aim 15-18 s (~20-24 beats at 80 BPM).
Example spec: shorts/EXAMPLE.json. Keep each day's spec in shorts/ so a Short can be re-rendered. Look at the --frames images before posting.

- 18 Dec: the FOLLOW end card shows the blurred CONTINUATION of the last shot (~2 s more). Never end on T1 35.8 bridge (bikini close-up from ~37.3)
  or T1 11.0 beach (title text from 14.6): end on a Pixabay clip instead. T1 70.4 red muscle car: keep it under 2.3 s (lamp/violence from 72.8).

## 12. YouTube per-video stats (added 20 Dec 2026, free)
`youtube-stats` Action runs daily (~06:17 SAST) and on push of yt-stats/request-*.txt -> yt-stats/videos.json (every upload: privacy,
duration, views, likes, comments) + yt-stats/duplicates.json (titles uploaded more than once). Use it for the weekly ranking instead of
guessing from channel totals. 20 Dec: 18 public duplicate copies from the 7-14 Dec double uploads were set to private via yt-actions.
- Still manual / ideas: IG+FB comment replies need a free Meta app Page token as a GitHub secret (Rudi); TikTok replies have no free API.
  Windsor reads are paused (Free plan = 1 account, 5 connected) -> use vidIQ (vidiq_instagram_my_post_analytics, 5 credits) or Metricool.
