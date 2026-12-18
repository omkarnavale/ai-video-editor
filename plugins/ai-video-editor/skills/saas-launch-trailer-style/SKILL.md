---
name: saas-launch-trailer-style
description: The "launch looks like a Netflix trailer" editing style for SaaS and startup launch films, studied from 5 public launch reels (Dec 2026). Manifesto voiceover over a fast montage of archival and stock footage, one word on screen at a time, flash frames, then a quiet product-name reveal on black. Use when making or editing a product launch film, teaser, or "Netflix trailer" style promo, event opener or brand film.
---

# SaaS launch trailer style

Studied in Dec 2026 from five public product-launch reels with the ai-video-editor skill's `study_style.py`. Three
are cinematic manifesto films, two are design-tool launches. To see a style like this for yourself, put five launch
films you admire in `references/saas-launch-trailer/` and run the study. **This is not a talking-head cut.** You build it from scratch from a voiceover,
footage clips and kinetic type. video-use's cut-the-pauses flow doesn't apply. The review player and the
export step do.

Two variants share the same pacing:
- **Cinematic manifesto** (3 of the 5). Archival and stock footage with a faded film
  grade. This is the main style.
- **Design-tool editorial** (2 of the 5). Cream paper grounds, product UI cards, collage and halftone imagery.
  Use it when the product is a creative or design tool, or when the user asks for "clean" or "editorial".

## Numbers (medians across the 5)

| | value | range |
|---|---|---|
| length | 32 s | 11-44 s |
| average shot | **1.1 s** | 0.74-1.82 s |
| cuts per 10 s | **8.8** | 4.6-13.3 (the talking-head reference was 3.4) |
| cuts in first 3 s | 5 | 1-6 |
| longest shot | 3-5 s, and it is almost always the end card | |
| VO pace | 145-165 wpm, read slow and deliberate | |
| VO starts | at 0.0 s, with no cold open before the first word | |
| silence | none: a sound bed runs under every frame (nothing under -45 dB) | |
| loudness | **-14 LUFS** in all five | |
| aspect | 16:9 (4 of 5), 1:1 (1) | |

## Script: the manifesto arc

Write the VO before anything else. All three manifesto films follow the same five beats, and each line is short
enough to sit on screen one word at a time:

1. **Sweeping truth** (0-5 s). A big, general line about people or history, with no product in it. For example:
   "Every generation inherits a harder problem." / "We have more tools than ever, and less time than ever."
2. **Escalation montage** (about 5-15 s). A list of three human milestones, each with a picture. For example: "We crossed oceans, lit
   the cities, and put a library in every pocket."
3. **The turn** (about 15-22 s). A short line that sets up the problem. For example: "But the work never got lighter." /
   "Everything got faster, except us."
4. **The promise** (about 22-35 s). "Imagine..." / "What if...", and second person: "What if it worked the way you think?"
5. **Reveal** (the last 4-8 s). The category line ("This is the new way to work."), then the product name
   alone, then the URL or CTA ("request access at yourproduct.com"). The product is never named before this.

Leave 1.5-4 s of music after the last word for the end card. In the shortest reference the VO ends at 7.7 s of 22 s,
and the rest is montage over music.

## Type (the main motion element)

- **One word or a short phrase at a time, shown as it is spoken.** Centre frame, on top of the footage, swapped
  every 0.3-0.8 s. Most cards are small: a clean grotesk, white, about 3-5% of frame height, mostly lowercase
  ("every", "pocket", "faster").
- **Every 4-6 s, one word goes giant.** It fills or overflows the frame, is often cropped by the edge, and carries
  motion blur or chromatic smear ("nothing", "now...", "you"). Save this for the beat words.
- **Word-on-black cards.** About 0.3-0.8 s of one small word on pure black or pure white, between footage shots. These
  set the rhythm more than the cuts do.
- **One accent colour per film**, used only on key words. The references used a neon yellow-lime, a neon green
  and an orange (on squares and brackets). Everything else is white or near-black.
- A serif option exists. Two of the references use a light serif (with italics on a key word) for a
  more editorial or prestige read. Pick one family per film and don't mix.
- One reference runs a small subtitle line along the bottom while the big word sits centre. Keep it optional, and small.
- Type effects: soft blur-in (3-6 frames), glow and halation on bright words, typewriter with a cursor (editorial variant), word-by-word build ("we decided / to build / something new").

## Picture

- **Footage over graphics.** Most shots are real footage. In the cinematic variant: archival history (moon landing,
  rocket launches, old newspaper front pages, early computers, factory
  machines), then modern life (crowds, keyboards, hands, friends laughing, highways from above), then one or two
  real figures of the category on stage.
- **Grade: faded film.** Blacks lifted to charcoal, highlights cream, low saturation with a teal-green or sepia cast.
  Heavy vignette, film grain, halation. About a third of shots go fully black and white. The modern footage is graded
  down to match the archive, so the two read as one film.
- **Frame-in-frame.** Footage sits small in a black field, sometimes with four corner brackets ("further apart"),
  or as a TV-in-a-frame shot. This is the move that most often reads as "premium".
- Product UI appears late and minimal: floating app icons (the tools the product connects to), or one clean
  card. Never a full screen-recording walkthrough.
- Editorial variant: cream or off-white paper ground, cut-out collage photos, a dark brown ground for UI cards,
  orange squares and `( )` brackets as framing devices, halftone or engraving texture on organic images (nautilus,
  pinecone, rose).

## Cuts and transitions

- Mostly **hard cuts**, around 1 per second, landing on phrase boundaries in the VO. Measured: 57-68% of cuts sit within
  120 ms of a word start, against 49-53% by chance. They follow the words more than the beat. Onset tests against the music were
  inconclusive, because the sound design is too dense.
- **Flash frames**: 1-3 frames of white or black between shots, several per film.
- **Whip, zoom-blur and pixel-stretch** smears into the giant-word cards.
- **Push-in** on stills and archive (slow scale 100 to 108% over the shot), so nothing is ever static.
- Opening: 5 cuts in the first 3 s, so the first frame already moves fast.

## Sound

- A continuous bed from first frame to last, a trailer or ambient-cinematic cue at 117-144 bpm, with risers into the turn and
  the reveal. The VO sits on top and is mastered with it to -14 LUFS.
- Dense sound design: whooshes on word cards, impacts on giant words, a sub hit on the product name.
  Make them with earshot (`whoosh/soft`, `whoosh/sweep`, impacts, risers) and keep them under the VO.
- The reveal gets a drop: the music thins or stops for the name card, then one hit.

## End card

Black (or the film's ground colour). The product wordmark appears small and centred, in white or the accent colour, and holds
1-2 s. Then the URL or CTA in smaller type below it. It can sit over a dim moving texture. Hold the end card for the
longest shot in the film (3-5 s).

## How to build it

1. Script the VO to the arc above. Record it, or generate it if the user has a voice. If the read is slow, shorten
   the pauses to about 0.4 s (cut only silence) and keep longer drops at the turn and before the reveal. Transcribe
   it with `transcribe_local.py` for word times. **Those word times drive everything.**
2. Shot list: one row per phrase, with `{start, end, footage, word card, effect}`. Offer to show the shot list and 4-6
   styleframes before the full render. Some people want to approve direction first; check `rules.md`.
3. Footage: user-supplied, licensed stock, or generated. **Don't lift footage, especially of real people, from
   reference films.** It is someone else's material. Use archive you have the rights to.
4. Build it either way:
   - **HyperFrames** (HTML + GSAP), a composition keyed to the word times. Read `.claude/skills/hyperframes/SKILL.md`.
   - **ffmpeg + Pillow**, the route a 1:44 event opener was built with, on this skill: the cut as data (shots, cards marked
     `^` giant / `*` accent and matched in order to the VO words, labels, title groups). Render each shot as a cached
     ffmpeg segment, draw the type layer per frame with Pillow (blur-in for small cards, a horizontal smear for giant
     words, glow on all type), pipe it as RGBA into one ffmpeg overlay pass, and add a light global grain.
   The grade, per shot: `curves` lifting blacks to about 0.07-0.09 and highlights down to about 0.93, `eq` saturation
   about 0.64 (or `hue=s=0` for archive), `colorbalance` with teal shadows and warm highs, a halation pass
   (threshold the highlights, `gblur` sigma about 13, tint warm, screen at 0.55), `vignette` and `noise`.
   Put low-resolution archive in a frame-in-frame (a small 4:3 window with corner brackets): it hides the softness
   and reads as premium.
5. Render, then `review.py add-version`, then notes, then approve. Export at the film's own aspect
   (`export.py --size 1920x1080` or `1080x1080`). Make a 9:16 version only if the user asks for Reels or TikTok,
   with the type kept centred.

## Don'ts

- Don't name the product before the reveal.
- Don't let a word card stay up longer than the word is being spoken, except on the end card.
- No saturated footage, no stock-footage gloss, and no more than one accent colour.
- No full-screen captions in the talking-head style. In this style the words on screen are the design.
