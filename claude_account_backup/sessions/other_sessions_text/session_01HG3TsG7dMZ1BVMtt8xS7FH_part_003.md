=== 2026-12-09T08:33:05.346327Z assistant
## Method

I parsed the MIDI data directly: tempo maps, meter, key signatures, programs, note onsets, durations and velocities. From that I estimated keys (duration-weighted pitch classes, correlated against major and minor profiles), built a bass line from each bar's lowest melodic note, and searched for repeated interval and rhythm cells. Nothing here comes from a score, so the key and chord readings are estimates. I analysed the eight plain versions first and covered the `SC` variants at the end.

## Overview

| Track | Tempo (BPM) | Meter | Length | Estimated centre | Form (from the bass line) |
|---|---|---|---|---|---|
| CITY | 208 | 5/4 | ~75 s | G, with no B | 4-bar cell repeated ~8×, then an 8-bar tail |
| DUNGEON | 78 | 4/4 | ~62 s | E minor, 6th absent | 16-bar ostinato, 5-bar tail |
| GEN2 | 96 | 4/4 | ~60 s | C minor | Phrase, near-repeat, then a G♯–G–C close |
| GEN3 | 112 | 4/4 | ~77 s | G Dorian | 36 bars in four blocks; ends alternating G and A |
| GENERAL | 86 | 4/4 | ~67 s | D, leaning Dorian | 16 bars on D, 8 bars on E, silent last bar |
| INTRO | 88 | 4/4 | ~65 s | E, ambiguous | Quartal bass (E–A–D); cadence on F♯ |
| MAIN | 92 | 4/4 | ~104 s | F♯ minor (strong) | ABA′: 16 + 8 + 16 bars |
| THEME | 112→116 | 4/4 | ~154 s | C, then D | AA′BCC′; tempo rises at bars 33 and 41 |

## Track by track

**CITY.** The only piece in 5/4. Its G centre omits B, so there is no leading tone; F♮ and C♮ are present, which gives a modal colour. The bass loops F–G–F–D, varied to F–G–D–G, then closes with A–G–E and ends on A rather than G. The top line is a clarinet (GM 71) cell of four eighth notes rising by +2, +3, +2, +2. Pizzicato strings (45) sit in the middle and acoustic bass (32) below. Velocities run from 7 to 127 in the bass and drums, the widest spread in the set.

**DUNGEON.** E minor with the 6th (C♮/C♯) nearly absent: E, F♯, G, A, B, D. The bass is an E–D–E–F♯ ostinato. Texture is a string ensemble (48) on top, flute (73), oboe (68), orchestral harp (46) playing 16th-note arpeggios, and acoustic bass (32). The top line oscillates in minor thirds (+3, −3) in quarter notes. Drums are flat at 127. The harp is the only line with real dynamic shaping (40–73).

**GEN2.** C minor, though the file's key signature says E♭ major. The pitch set fits both; the C-centred bass favours C minor. The bass is a four-bar C pedal, then a chromatic F–E♭–C♯–E♭ figure, then C, G♯, G, C, which closes by moving chromatic-to-diatonic. The lead is a square-wave synth (80), with drawbar organ (16), slap bass (37) and English horn (69). The lead cell is −1, +1, −3, +2, +5. Velocities are flat per channel, and drums vary from 90 to 120.

**GEN3.** G Dorian. The pitch set is G, A, B♭, C, D, E, F, with no B, which rules out G major. Its harmony is the bass alternating G and F for about 14 bars, then A and D, then G and A to the end, so it does not close on the tonic. Instruments: metallic pad (93) on top, finger electric bass (33) in the 24–33 range, and marimba (12) playing 581 sixteenth-level notes built from a six-note cell (+4, +5, −12, +3, +4, +5) repeated about 80 times. The drum part is the densest in the set, with 771 hits, 576 of them pedal hi-hat. Dynamics are flat throughout.

**GENERAL.** Pitch set D, E, F, G, A, B, C, which fits D Dorian better than D major (F♯ is only 4%, while F♮ and C♮ are present). The bass is a 16-bar D pedal, then an 8-bar E pedal, and bar 25 is silent, so the piece ends on E. The lead is tremolo strings (44) in whole notes with the cell −2, −3, +1, +4, −2, −3. Other voices: acoustic bass (32), halo pad (94), an FX "brightness" line (100), and tambourine (54) in the drums.

**INTRO.** The pitch set is mostly E, F♯, G, A, B, with C♯, D and G♯ almost absent. G♮ (12%) outweighs G♯ (4%), which argues for minor over major, though the estimator narrowly favours E major (0.69 vs 0.66). The bass is built on fourths and fifths: E–A–D, E–A, then F♯–B. That gives an open, quartal sound with no triadic cadence; the piece closes on F♯. The top figure is a 16th-note descent of −2, −2, −1, −2, −2, −2, a major-scale run in the FX "goblins" channel (101), repeated six times. Voices: acoustic bass (32), flute (73) switching to a sweep pad (95) at bar 3, and choir aahs (52). Velocities for the choir (48–70) and drums (30–100) vary.

**MAIN.** F♯ natural minor (Aeolian): all seven pitch classes are present, and the estimator returns the highest correlation in the set (0.97). The key signature reads A major, its relative major. Form is ABA′: bars 1–16 play E8, C♯4, E3, F♯, bars 17–24 are a contrasting eight-bar phrase (A, E, B, D, A, E, B, F♯), and bars 25–40 repeat bars 1–16 exactly. Voices: acoustic bass (32), string ensemble 2 (49), vibraphone (11) with 639 notes at 16th level, the largest line in the set, and ocarina (79). The vibraphone ranges 10–90 in velocity and the drums 87–127, so this is the widest-dynamics track. No melodic cell of four or more notes repeats three times in the top line. The repetition lives at the form level and in the vibraphone texture.

**THEME.** The longest track and the densest, with 2,276 notes. Pitch classes C, D, F, G, A dominate, with a chromatic D♯ (8%). The bass runs C–G for 16 bars, repeats it, then C–F (bars 33–40), then D–A (bars 41–56), then D–A to the end. The second half is effectively a shift from C to D. Tempo rises from 112 to 114 at bar 33 and to 116 at bar 41, both section changes. The melody's timbre also changes: alto sax (65) for bars 1–4, square lead (80) from bar 5, sawtooth lead (81) from bar 11, and square again at bar 17. Synth strings 2 (51) provide long pad notes, with finger bass (33) and a square lead (80) below. The drum kit is dense: 586 closed hi-hats, 207 kicks, 146 snares, and toms. Plain velocities are almost flat.

## The soundtrack as a whole

- **Modal, not functional.** Dorian (GEN3, GENERAL), Aeolian (MAIN, GEN2), Mixolydian-leaning (CITY) and quartal (INTRO). Bass pedals and ostinatos carry most of the harmony, and cadences are rare.
- **Form is cyclic.** Most tracks loop a short bass cell. MAIN (ABA′) and THEME (AA′BCC′) are the only clear large-scale designs.
- **Tempo is mostly 78–112 BPM.** CITY, at 208 BPM in 5/4, is the outlier, and THEME accelerates in two steps.
- **Palette.** Folk and orchestral colours (clarinet, oboe, English horn, flute, ocarina, harp), mallets and plucked strings (marimba, vibraphone, pizzicato), chiptune leads (square and sawtooth), and pads and FX for atmosphere. The track names (CITY, DUNGEON, MAIN, INTRO) suggest game-state music. That is my inference from the names.
- **Rhythm.** Ostinatos at 16th-note level (GEN3 marimba, MAIN vibraphone, DUNGEON harp, THEME hi-hats) contrast with slow whole-note melodies (GENERAL).
- **Dynamics.** Mostly static, one velocity per channel. Real shaping appears in CITY, MAIN, INTRO and the DUNGEON harp.

## Correction to my earlier SC comparison

I said the `SC` files differ only in instrument numbers. That was incomplete:

- **Dynamics change in both directions.** CITY, MAIN and INTRO are flattened to one velocity per channel. GEN2 and THEME gain variation on every channel. DUNGEON is shifted up by 10 on some channels.
- **One octave transposition.** MAIN's channel 4 is an octave higher in the `SC` file (range 45–62 becomes 57–74). The instrument changes from vibraphone to marimba.
- **A drum swap.** In GENERAL, the tambourine (54) becomes an electric snare (40).
- **Small note change.** CITY's `SC` file has three extra notes.
- **Also corrected:** my earlier motif rhythm names were off by one level. For example, an eighth note was labelled "16th." The names above are correct.

## What the data can't tell you

- Chord symbols, voice leading and cadence analysis beyond bass-root readings.
- Intended dynamics. MIDI velocity is the closest proxy, and it may not match the composer's markings.
- How any of this sounds. The instrument names are the standard General MIDI meanings. A Sound Canvas or any other synth will voice them differently.
- Whether these eight tracks are the whole soundtrack. This is the demo's set only.

Next I could write this as a document you can keep, or build a recreation sketch for one track: its key, bass cell, lead timbre, drum pattern and dynamic approach.
=== 2026-12-10T19:27:43.610622Z user
this is fine data, but its not an answer to what i asked for. discuss

=== 2026-12-10T19:28:12.354558Z assistant

=== 2026-12-10T19:28:18.730236Z assistant
You're right. I gave you measurements and a feature list. You asked what makes each piece what it is, and how a composer would make something new that feels the same. Below is that discussion. I've marked where I'm interpreting rather than measuring.

**The shared idiom**

The eight tracks share a way of building music, not a key or a tempo. A bass figure barely moves, a short melodic cell repeats, and the lead stays mostly stepwise in one register. Harmony comes mainly from pedal points, so the composers were thinking in loops and lines rather than chord progressions. That is why the pieces feel static even when the notes move. The modes are chosen on purpose: Dorian, Aeolian and Mixolydian-leaning colour rather than functional major and minor. Most endings avoid a strong tonic arrival.

The medium is part of the idiom too. These were written for a General MIDI-style module, so the timbres are a palette of named colours (clarinet, marimba, choir, halo pad), and velocity is a coarse dynamics tool. The composer's orchestration is the sound module's palette. That is much of the essence, and it's hard to recreate without similar sounds.

**What each piece is doing**

*CITY* is restless. In a fast 5/4, the bass circles F and G and never settles, while a clarinet cell keeps restarting. The missing B means G is never fully entered as home. It feels busy and unresolved, not like a tune.

*DUNGEON* is the most atmospheric. It is sparse and minor, with a harp scattering 16th-note arpeggios over a bass ostinato. Here I'd say the texture carries the mood more than the melody does.

*GEN2* is stiff and slightly sinister. A C pedal holds still while the chromatic figure F, E♭, C♯, E♭ pulls against it, and a square lead sounds like a cold synthetic voice over organ. The tension is chromatic, and the stability is the pedal.

*GEN3* is the machine piece. Marimba sixteenths repeat a six-note cell over a metallic pad and pedal hi-hats. The G–F alternation is the only harmonic motion, and the piece ends on A rather than G, so motion stops without resolving.

*GENERAL* is the slowest and most open. Whole-note tremolo strings hang over D, then an E pedal, then a silent bar. CITY loops; GENERAL waits. It ends on E, so it sounds like it is still listening for an answer.

*INTRO* is ceremonial and open. Fourths in the bass (E–A–D) replace triads, choir and a sweep pad sit above, and the close lands on F♯ without arriving home. It reads as a threshold: it opens a space without declaring a key.

*MAIN* is the most composed. It is the only track with a clear large form (ABA′, with the A returning exactly), and F♯ minor is unambiguous. The strings and vibraphone give it the most song-like shape, and its dynamic range makes it the most expressive. It is the closest thing in the set to a theme with a home.

*THEME* is the anthem. The sax tune changes timbre at bars 5, 11 and 17, so the melody is re-coloured as it goes. Tempo steps up at bars 33 and 41, and the bass moves from C to D at bar 41, so the lift comes from both harmony and speed. My reading of its planning rests on the bass and tempo; I haven't analysed the melodic contour or phrase lengths in depth.

**How a composer would recreate it**

1. **Choose the mode and name the omitted degree.** The missing degree is the signature: no leading tone in CITY, no sixth in DUNGEON, no B in GEN3, no C♯ in INTRO.
2. **Write the bass before the chords.** Most of these tracks are driven by pedals and ostinatos, so the bass figure decides the harmonic meaning.
3. **Use one short cell and repeat it.** Three to six notes with a rhythmic identity. Vary it by octave, timbre or starting point, not by adding new material. That is how these pieces hold their attention over 60 to 150 seconds.
4. **Layer in fixed roles.** A bass, a rhythmic figure (8ths or 16ths), a sustained pad, and one lead. Change the lead's timbre at phrase boundaries, as THEME does, rather than changing its notes.
5. **Keep most dynamics flat.** Reserve shaping for one or two lines such as harp, vibraphone or choir. Flat velocity is part of the sound.
6. **Mark sections with the bass and tempo, not the whole texture.**
7. **End away from the tonic about half the time** (GEN3, GENERAL, INTRO). An open close is central to this set.

A test: play your piece beside an original on the same module. If a listener can't tell the mode from the first eight bars, the omission isn't doing its job.

**What I can't tell you yet**

I can't listen, so my readings of mood are interpretations of the note data. The SC variants may matter more than I've treated them: the SC-55 palette and MAIN's octave shift change how a piece feels, and I've only described them as data. I also haven't measured how density or intensity change over time, which is how a composer would locate the climax. I can close that gap.

Should I write a recreation sketch for one track, such as MAIN or CITY, covering its bass, cell and timbre plan?

=== 2026-12-10T21:54:21.895588Z user
theres more to it than this but i'm unsure how to convey it.

for example, a funeral dirge and the Harry Potter theme are both written in minor keys, but note choices, progression choices, etc., evoke very different experiences, one being heavy and oppressive, the other being curious and mysterious.

similarly, the Ocarina of Time temple of time theme and "black magic woman" by carlos santana both use the dorian mode, very differently for very different experiences. how is this done?

=== 2026-12-10T21:54:27.954862Z assistant

=== 2026-12-10T21:54:28.082399Z assistant
I'll check the musical details of the pieces you named before I explain the differences.

=== 2026-12-10T21:54:28.350765Z assistant
TOOL: WebSearch {"mode": "standard", "query": "Ocarina of Time Temple of Time theme key mode Dorian analysis"}

=== 2026-12-10T21:54:28.642538Z assistant
TOOL: WebSearch {"mode": "standard", "query": "Black Magic Woman Santana chords key Dorian F# natural sixth analysis"}

=== 2026-12-10T21:54:28.904745Z assistant
TOOL: WebSearch {"mode": "standard", "query": "Harry Potter theme John Williams key D minor analysis chords melody"}

=== 2026-12-10T21:54:33.379711Z user
TOOL_RESULT: Web search results for query: "Harry Potter theme John Williams key D minor analysis chords melody"

Links: [{"title":"John Williams Themes, Part 6 of 6: Hedwig’s Theme from Harry Potter","url":"https://filmmusicnotes.com/?p=1989"},{"title":"Music of the Harry Potter films","url":"https://wikipedia.com/wiki/Harry_potter_theme"},{"title":"HARRY POTTER AND THE CHAMBER OF SECRETS (2002) – Thematic Analysis","url":"https://jwfan.com/?p=3563"},{"title":"Hedwig's Theme","url":"https://wikipedia.com/wi

=== 2026-12-10T21:54:33.587518Z user
TOOL_RESULT: Web search results for query: "Ocarina of Time Temple of Time theme key mode Dorian analysis"

Links: [{"title":"Trends Popular Progressions","url":"https://www.hooktheory.com/theorytab/view/koji-kondo/temple-of-time---ocarina-of-time"},{"title":"medlis melodies the temple of times musical ruins","url":"https://zeldauniverse.net/2026/08/17/medlis-melodies-the-temple-of-times-musical-ruins/"},{"title":"Sun's Song","url":"https://scalar.usc.edu/works/mythical-historicism-as-orientation-in-the-lege

=== 2026-12-10T21:54:35.754031Z user
TOOL_RESULT: Web search results for query: "Black Magic Woman Santana chords key Dorian F# natural sixth analysis"

Links: [{"title":"Black Magic Woman in F#","url":"https://www.guitarcomposerstoolbox.com/latin-standards/black-magic-woman-in-f-sharp"},{"title":"Black Magic Woman","url":"https://en.wikipedia.org/wiki/Black_Magic_Woman"},{"title":"Black Magic Woman","url":"https://wikipedia.com/wiki/Black_Magic_Woman"},{"title":"youtube carlos santana teaches black magic woman 1996 dorian aeolian mixolydian mo

=== 2026-12-10T21:55:07.576273Z assistant

=== 2026-12-10T21:55:15.984895Z assistant
The mode or key tells you which notes are available. It doesn't tell you what the music does with them. Two pieces can use exactly the same notes and feel completely different, because the feeling comes from how the music treats those notes. Here are the main levers, using your two pairs.

## The levers

1. **Home and pull.** Does the music keep returning to its tonic like a verdict, or does it wander away and hover? A dirge returns to i with finality. Hedwig's theme establishes E minor and then keeps unsettling it.
2. **Chromatic colour.** Raised or lowered notes are where most of the emotional charge sits. Raised 4ths, raised 7ths and chromatic chords read as bright, strange or tense. Lowered notes in a natural minor scale read as heavy.
3. **Harmonic rhythm.** How often the chords change. Slow changes feel vast and fixed. Fast changes feel busy or driven.
4. **Bass motion.** A falling bass line is gravity (the "lament bass" of dirges). A pedal is stillness. An ostinato is a loop. No bass at all lets the melody float.
5. **Melodic contour and intervals.** Falling lines feel like grief. Leaps and small wavering steps feel curious or uncertain.
6. **Meter, tempo and rhythm.** 3/4 sways. A backbeat drives. A slow even pulse is processional.
7. **Timbre and register.** Low strings and brass weigh things down. Glockenspiel, ocarina and electric guitar each bring a different character to the same notes.
8. **Expectation.** Whether the expected resolution arrives on time. Dirges deliver it on schedule, which is why they feel inevitable. Mystery withholds it or swaps it for a surprise.

## Funeral dirge vs. Hedwig's theme (both minor)

The dirge uses the levers toward the same end. It is slow, low, and its bass falls. Its chords are mostly diatonic, so the lowered notes of natural minor weigh it down. Each cadence arrives where expected, so the piece feels fixed and inescapable. Every gesture points downward and home.

Hedwig's theme is in E minor, per [Wikipedia's article](https://en.wikipedia.org/wiki/Hedwig%27s_Theme). It works against expectation through chromatic colour. The sixth bar's chord (B, D♯, F, A♯) contains two notes that E minor doesn't have (F♮ and A♯), and the theme briefly enters D♯ minor. The melody raises the fourth (A♮ to A♯) in bar 13. Then the harmony moves through G minor, F minor, A minor and F♯7 before returning home. Each step is slightly off, so the listener keeps expecting resolution that is delayed. Per [the Classic FM and other coverage](https://m.csmonitor.com/The-Culture/Culture-Cafe/2011/0719/The-music-of-Harry-Potter-A-glockenspiel-and-E-minor-make-for-an-iconic-theme-song), the glockenspiel is part of the sound. It is bright and sparse, so the strangeness reads as curiosity rather than dread.

## Temple of Time vs. Black Magic Woman (both Dorian)

Both can be built on D with a raised sixth (B natural), and that single note is the Dorian signature in each. What differs is everything around it.

- **Temple of Time.** [Hooktheory's transcription](https://www.hooktheory.com/theorytab/view/koji-kondo/temple-of-time---ocarina-of-time) lists it as D Dorian in 3/4 at 72 BPM. [Zelda Universe](https://zeldauniverse.net/2026/08/17/medlis-melodies-the-temple-of-times-musical-ruins/) says the original has no harmony at all. Without chords, nothing pulls the melody toward a cadence, so each note hangs in the air. The raised sixth is the only light in a still, slow, ritual texture. The mood is ancient and solemn.
- **Black Magic Woman.** The sources put the common version in D minor with the raised sixth in the solo, per [Guitar Composer's Toolbox](https://www.guitarcomposerstoolbox.com/latin-standards/black-magic-woman-in-f-sharp) and [Ultimate Guitar's chords](https://tabs.ultimate-guitar.com/tab/santana/black-magic-woman-chords-1086950). The chords there (Dm7, Am7, Gm, A7) include an A7, which brings in a C♯, the leading tone to D. That is a strong pull, and the chord changes quickly. A rock backbeat, electric guitar and a repeating riff then turn the same raised sixth into swagger and insistence.

So Black Magic Woman uses the raised sixth as a colour inside a groove and a dominant pull. Temple of Time uses it as a single light note in an unharmonised, floating texture. Same note, opposite experience.

## Caveats

- The Black Magic Woman Dorian reading rests on the solo and one source. Another source treats the F♯ version as Mixolydian over its dominant chords, and the chord sources disagree on the IV chord. I haven't verified the riff itself.
- For Temple of Time, the sources agree on D Dorian and no harmony. The Breath of the Wild version's key is disputed.
- I can't listen to any of these, so the affect descriptions are analytic readings of the notes and sources, not reports of hearing them.

If you want, I can apply these eight levers to the Mordor tracks, which would give a direct answer to "what makes each one feel the way it does."

=== 2026-12-10T21:59:27.969530Z user
sure

=== 2026-12-10T21:59:30.187593Z assistant

=== 2026-12-10T21:59:30.420705Z assistant
I'll measure the levers I haven't yet quantified, such as melodic leaps, contour and bass change rate, so the descriptions rest on numbers.

=== 2026-12-10T21:59:34.573196Z assistant
TOOL: Bash {"command": "cd /tmp && cat > /tmp/claude-0/-home-user/388f4cdc-a10b-5122-b643-f3ac805b6143/scratchpad/levers.py <<'EOF'\nimport sys, os, glob\nfrom collections import Counter\nimport importlib.util\ndef load(p, n):\n    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m\nan = load('/tmp/claude-0/-home-user/388f4cdc-a10b-5122-b643-f3ac805b6143/scratchpad/analyze.py', 'an')\nst = load('/tmp/claude-0/-home-user/388f4cdc-a10b-

=== 2026-12-10T21:59:34.924900Z user
TOOL_RESULT: CITY.MID       melody ch4 n= 134 step%=  73 leap%=  10 up/down=70/63 | bass changes/bar=0.96 | vel sd=21.6
DUNGEON.MID    melody ch2 n=  65 step%=  11 leap%=   5 up/down=28/26 | bass changes/bar=0.52 | vel sd=30.1
GEN2.MID       melody ch1 n= 113 step%=  64 leap%=  21 up/down=54/53 | bass changes/bar=0.52 | vel sd=14.0
GEN3.MID       melody ch4 n= 576 step%=   0 leap%=  50 up/down=432/143 | bass changes/bar=0.58 | vel sd=7.8
GENERAL.MID    melody ch2 n=  24 step%=  52 leap%=   9 up/down=8/15 | b

=== 2026-12-10T21:59:50.383299Z assistant

=== 2026-12-10T21:59:59.270515Z assistant
These are interpretations of measured note data, not reports of hearing the tracks. The table gives the numbers behind the descriptions. "Bass changes/bar" is a rough count of how often the lowest line changes pitch class per bar.

| Track | Melody steps | Leaps (≥5 semitones) | Contour (up/down) | Bass changes/bar | Velocity spread |
|---|---|---|---|---|---|
| CITY | 73% | 10% | 70/63 | 0.96 | high |
| DUNGEON | 11% (thirds) | 5% | 28/26 | 0.52 | mostly flat |
| GEN2 | 64% | 21% | 54/53 | 0.52 | moderate |
| GEN3 | 0% (cell of thirds, fourths, octave) | 50% | 432/143 | 0.58 | flattest |
| GENERAL | 52% | 9% | 8/15 | 0.08 | high |
| INTRO | 93% | 7% | 5/66 | 0.79 | high |
| MAIN | 63% | 11% | 29/36 | 0.39 | widest |
| THEME | 70% | 11% | 146/146 | 0.25 | low |

## The eight tracks through the levers

**CITY: restless bustle.** The home is weak: G with no B and a natural F. The bass changes often (0.96 per bar) but cycles, so the motion is busy rather than going anywhere. The melody is mostly stepwise and rises and falls evenly. The 5/4 meter at 208 BPM is the strongest lever; the odd grouping keeps you slightly off-balance. The clarinet, pizzicato strings and acoustic bass are light, quick timbres. The closing bass lands on A, not G, so the piece ends without settling.

**DUNGEON: confinement and dripping water.** This is the most anchored track: E is the home, with E and B carrying about half the sounding time. It is modal, with no raised notes and the sixth absent, so nothing lifts it. It moves slowly (0.52 bass changes per bar) and repeats one bass figure for 16 bars, which feels like being shut in. The melody is almost all thirds, and the harp's 16th-note arpeggios drip over it.

**GEN2: cold menace.** This one is the clearest case of the chromatic lever. The C pedal holds still while F, E♭, C♯ and E♭ pull against it. The melody leaps more than most (21%), so it sounds jumpy, and the square lead sounds synthetic and cold. The slap bass and drawbar organ add a hard edge. The ending, G♯–G–C, is a firm verdict rather than a soft arrival.

**GEN3: machinery.** The marimba builds a rising ratchet (432 up, 143 down) and then drops an octave, over and over. Half the melodic moves are leaps, which feels mechanical. Velocities barely vary, the flattest in the set, so the sound is relentless. The G–F and G–A alternation never resolves, and the piece ends on A.

**GENERAL: vast waiting.** Harmony barely moves (0.08 bass changes per bar), so each bar feels like the same moment held open. The whole-note tremolo strings mostly fall (15 down, 8 up), which suggests sighing or looking out over a distance. The soft pads and FX stay distant. It ends on E, not the D it hovers around, so it sounds unfinished.

**INTRO: ceremony.** The melody is almost entirely steps (93%) and falls for 66 of its 71 moves, like a slow, processional descent. The harmony is quartal (E–A–D), so it has no triadic colour. The choir is the ceremonial voice, and its velocity varies, so the sound swells and recedes. The track never lands on E and closes on F♯, which keeps the ceremony open-ended.

**MAIN: dignified sorrow.** This has the strongest home: F♯ minor, with all seven natural minor pitches present. The melody is mostly steps (63%) and balances rising and falling, so it sings rather than lurches. Its harmony moves slowly (0.39 per bar). Strings, vibraphone and ocarina give it a warm, human voice. It has the widest dynamic range, so it breathes. The exact return of the A section gives it the feeling of a formal lament.

**THEME: forward anthem.** The melody is even and singable (146 up, 146 down, 70% steps). Harmony changes slowly (0.25 per bar), so the energy comes from elsewhere: the tempo rises at bars 33 and 41, the lead changes timbre at bars 5, 11 and 17, and the dense hi-hats drive it on. Velocities are nearly flat (spread 8.5), so the lift is in tempo and texture rather than dynamics. The move to D at bar 41 reads as a new horizon.

## What separates them

- **Home and pull** separate the anchored tracks (DUNGEON, MAIN) from the unsettled ones (CITY, GEN3, GENERAL).
- **Chromatic colour** is the cold lever (GEN2 alone, in pitch terms) and the source of its menace.
- **Harmonic rhythm** splits the busy tracks (CITY, INTRO) from the held ones (GENERAL, THEME, MAIN).
- **Contour** splits the falling tracks (INTRO, GENERAL) from the ratchet (GEN3) and the balanced ones (MAIN, THEME).
- **Dynamics** split the expressive tracks (MAIN, CITY, INTRO) from the flat, mechanical ones (GEN3, THEME, GEN2).

In short: MAIN is dignified sorrow, DUNGEON is confinement, GEN2 is cold menace, GEN3 is machinery, GENERAL is open waiting, INTRO is ceremony, CITY is restless bustle, and THEME is forward momentum.

Do you want me to write the recreation sketch for one of these, with its bass figure, melodic cell, timbre plan and dynamics?
