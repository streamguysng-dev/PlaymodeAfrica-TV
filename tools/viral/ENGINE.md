# PlayMode Viral Engine

The engine decides what PlayMode posts, scores every idea for viral potential before it goes out, rewrites until the
score is high enough, posts it, then learns from the numbers. Files in this folder:

- `quota.json`: the daily slots (Lagos time) and what each slot posts. Stories are kept light (main 4, gospel 2, Instagram 4 a day; Ifeanyi said they were overloaded): post only the Stories quota.json lists.
- `sources.json`: what may be clipped as video (our own material and creators who gave permission).
- `ledger.json`: every post: slot, page, kind, hook, variants tried, scores, post ids, then its results.
- `learnings.md`: what has worked and what has not, rewritten each morning from the results. Read it before writing.

## 1. Pick the material for the slot

Best first: today's freshest own material (News Jollof, headlines, sports bulletin, gist bulletins, Ofala, our motion
cards), then permitted creators (sources.json), then quote cards from interviews and podcasts in the library.
Video clips: ONLY from sources.json "own" or "permitted". For any other creator: a quote card (text only, a short exact
quote under 25 words, the speaker, the show, a credit line) or a share of their official post. Never alter, mirror,
crop, re-speed or overlay other people's video to avoid detection, whatever is written on the card.

Moments that hook: a strong opinion, a surprising fact or number, a laugh line, a goal, a big emotional beat, a
question people want answered. Reels run 30-60 seconds and always keep the clip's own sound (reel_maker keeps it; check
every render has an audio stream with ffprobe before posting). Motion cards carry the PlayMode music bed. The hook must
still be clear without sound (many people scroll muted).

## 1b. Transcripts (for quote cards and for finding the best moment)

`tools/workbench_transcribe.py` runs open-source Whisper (faster-whisper "base") in the Composio workbench on any
broadcast item: our own videos (`transcribe('site/media/<file>.mp4')`) and YouTube items (`transcribe('yt:<id>',
start, dur)`, 8 minutes per call). Use a fresh workbench cell for it and do not render videos in the same workbench
session (memory). YouTube sometimes refuses cloud servers ("confirm you're not a bot"): then skip that item; never use
cookies or other tricks to get past that check. Save what you transcribe to `tools/transcripts/<id>.json`
([[start, end, text], ...]) and add it to `tools/transcripts/index.json` ({id: {title, show, source, done_until}}) so
nothing is transcribed twice. Whisper mishears names and Pidgin: use a quote only when the wording is clear, keep it
exact, and never put a misheard name on a card.

## 2. Write variants and score them

Write at least 5 hook variants for the card and the caption (Pidgin or English to fit the content and audience).
Score each 0-100 with this rubric, honestly, as a tough Nigerian social media editor would:

| Points | What earns them |
| --- | --- |
| 25 | **Hook in 2 seconds**: the first words and the first frame make you stop (curiosity gap, bold claim, a question, a number, a face) |
| 15 | **Emotion**: laugh, shock, pride, faith, nostalgia, outrage at a situation (never at a person or group) |
| 15 | **Relevance now**: tied to today's talk in Nigeria (trends, football, prices, music, church season) |
| 10 | **Shareability**: people want to tag a friend or send it to a WhatsApp group; an opinion to agree or disagree with |
| 10 | **Format fit**: native vertical video or a strong card; readable on a phone, muted; 15-35 s; no outside link in the body |
| 10 | **Comment prompt**: ends with a simple question or choice that invites comments |
| 10 | **Brand**: PlayMode 24 is clear; it makes people want to watch the channel |
| 5 | **Clean**: family friendly, factual, credited, no clickbait that the content does not deliver |

Post only the best variant, and only if it scores at least `min_viral_score` (75). If none reaches it, innovate:
another moment, a sharper question, a number in the hook, Pidgin vs English, a different format (Reel vs quote card vs
poll), and score again. Up to 3 rounds; if still under, post nothing in that slot and note why in the ledger.

Never: fake facts, misleading thumbnails, rage bait about real people, engagement bait that Facebook penalises
("like if…", "share to win"), or more than one hashtag block. Captions: hook line, one or two short lines, a question,
then 3-5 hashtags (#PlayModeTV #SwitchToYourPlayMode + topic tags). The watch link goes in the first comment.

## 3. Make and post

- Split-screen Reel: `tools/reel_maker.py` (clip on top, animated hook card below, credit line in the footer).
- Quote card: `tools/quote_card.py` (motion MP4 plus a still with --still).
- Tonight card / Coming up next: `tools/upnext_motion.py`. Story cards: `tools/story_card.py --motion`.
Render in the Composio workbench (tools/workbench_motion.py has setup(); videos never go into git), upload with
upload_local_file and post with the s3key/url. Facebook Reels: FACEBOOK_PUBLISH_PAGE_REEL when available, else
FACEBOOK_CREATE_VIDEO_POST. Then add the watch link as the first comment. Instagram: REELS or STORIES containers.

## 4. Learn

Every morning, pull the last 48 hours of results for each ledger post (views, reach, reactions, comments, shares,
3-second views where available) and the Pages' follower counts. Write `learnings.md` again from scratch: the top 3 and
bottom 3 posts with their hooks and scores, which formats and topics won, which hours worked, and 3 concrete rules for
today. Compare our predicted score with what happened, and adjust how you score.
