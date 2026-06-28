# Consistency Generation Playbook — "Sleep" (164 scenes)

This playbook batches all 164 scenes by **recurring character / locked set** instead of generating them in script order (S01 → S164). Generating in script order forces you to swap reference sheets in and out constantly, and every reload nudges the model off-model — faces drift, sets re-decorate themselves, palettes wander. By batching per character you keep the *same* reference sheet (and the *same* approved anchor image) loaded across the whole run, so VIEWER stays one person, the FARMHOUSE stays one room, and Dr. Wehr's lab stays one lab. Generate every shot that shares a character/set back-to-back, then move on.

## The 3-step batch method

For each batch below, work in this exact order:

1. **Generate the ANCHOR shot first and approve it.** Pick the batch's anchor scene (the clean, well-lit, full view of the character/set). Iterate on it alone until the character and set are exactly right. This single approved frame becomes the visual ground-truth for the whole batch. Do not generate anything else in the batch until the anchor is locked.

2. **For every other shot in the batch, upload BOTH (a) the character reference sheet AND (b) the approved anchor image**, and instruct the model: *"same character, same set — match the face, wardrobe, and room from the attached reference."* The sheet fixes the identity; the anchor fixes the lighting/set/style so the batch reads as one continuous world.

3. **For multi-character shots, upload ALL relevant sheets plus the relevant anchors** (e.g. GOODWIFE + FARMER two-shots get both sheets and the two-shot anchor; the STONE_AGE_FAMILY + GRANDMOTHER pile gets both sheets). Name who is who in the prompt so the model assigns the right face to the right body.

> **Baked-text rule (applies everywhere):** never let the model render legible words/numbers (clock faces, calendars, charts, book titles, parchment, map labels). Keep them vague or absent and add the real text as an editing overlay. Scenes with this risk are flagged below.

## Master generation order

Generate the six character/set batches first (sheet stays loaded), then the style-only NO_CHARACTER batch last.

| Order | Batch | Reference sheet(s) | Locked set | Scenes |
|-------|-------|--------------------|-----------|-------:|
| 1 | VIEWER | `VIEWER` (+ `S01.png` room ref) | VIEWER_BEDROOM | 18 |
| 2 | GOODWIFE_FARMER | `GOODWIFE`, `FARMER` | FARMHOUSE | 22 |
| 3 | GRANDMOTHER | `GRANDMOTHER` (+ `STONE_AGE_FAMILY`) | CAVE_SHELTER / OUTDOOR_NIGHT | 4 |
| 4 | WEHR_LAB | `SCIENTIST` (Dr. Wehr + volunteers) | LAB | 11 |
| 5 | HUNTER_GATHERER | `HG_ELDER_YOUTH` | SAVANNA_CAMP | 12 |
| 6 | STONE_AGE_FAMILY | `STONE_AGE_FAMILY` (+ `GRANDMOTHER`) | CAVE_SHELTER | 12 |
| 7 | NO_CHARACTER (style-only) | — (no sheet) | various / NONE | 85 |
| | **Total** | | | **164** |

---

## Batch: VIEWER

- **Reference sheet(s):** `VIEWER` — also upload `S01.png` as the room reference on every bedroom shot.
- **Locked set:** VIEWER_BEDROOM (teal walls, wood nightstand, grey duvet, city-night window).
- **ANCHOR scene:** **S01** (locked VIEWER_BEDROOM establishing shot; doubles as the room reference — export its render as `S01.png`). S145 is a second strong anchor candidate for the late-film return beats.

| Scene | Descriptor | Flags / extra refs |
|-------|-----------|--------------------|
| S01 | Bedroom establishing, viewer asleep | ANCHOR; export render as `S01.png` |
| S02 | Overhead, eyes shut | upload `S01.png` |
| S03 | Wide bedroom, city-night window | upload `S01.png` |
| S04 | Close on sleeping face, moonlight | upload `S01.png` |
| S05 | Asleep with ancestor silhouettes | silhouettes generic/non-recurring; upload `S01.png` |
| S145 | Return, asleep with phone glow | 2nd anchor; upload `S01.png` |
| S146 | Jolting awake, clock 3 AM | clock = baked-text risk, overlay time in edit |
| S147 | Staring anxiously at ceiling | — |
| S148 | Same 3 AM scene re-lit warm | continuity with S146/S147 |
| S149 | Awake, ancestral sleepers behind | background silhouettes not named cast |
| S152 | Pulling blanket close in sleep | — |
| S153 | Half-waking, posed like sentinel | GRANDMOTHER pose ref only, she is not in shot |
| S154 | Calm with soft warm glow | — |
| S155 | Reaching for glowing phone, 3 AM | keep clock numerals out / overlay |
| S157 | Firelit sleepers dissolve into viewer | transition; VIEWER is anchor figure |
| S158 | Mirrored ancestor + viewer waking | ancestor one-off, not named cast |
| S159 | Choosing not to reach for light | — |
| S160 | Serene, breathing slowly (outro) | — |

## Batch: GOODWIFE_FARMER

- **Reference sheet(s):** `GOODWIFE`, `FARMER` (upload both on any two-shot or household scene).
- **Locked set:** FARMHOUSE (candlelit interior, low hearth, box-bed; dusk exterior).
- **ANCHOR scenes:** **S09** (FARMHOUSE exterior, set-lock) and **S10** (FARMHOUSE interior, set-lock) lock the set with no cast; **S12** is the clean GOODWIFE anchor; **S13** is the GOODWIFE+FARMER two-shot anchor. Approve S10 + S12 + S13 before the rest.

| Scene | Descriptor | Flags / extra refs |
|-------|-----------|--------------------|
| S09 | Farmhouse exterior establishing, dusk | ANCHOR (set); no cast |
| S10 | Farmhouse interior, candlelight hearth | ANCHOR (interior set); no cast |
| S11 | Farmhouse as dot of light, countryside | exterior establishing, no cast |
| S12 | Goodwife close-up with candle | ANCHOR (GOODWIFE) |
| S13 | Goodwife + farmer climbing into box-bed | ANCHOR (two-shot); both sheets |
| S14 | Family asleep in box-bed | both sheets |
| S16 | Wide sleeping family, moon halfway | both sheets |
| S17 | Goodwife's eyes opening, ember light | — |
| S18 | Household stirring awake in box-bed | both sheets |
| S19 | Goodwife sitting up serene | regen to drop baked title — watch baked-in text |
| S29 | First-person POV inside box-bed | no cast visible; upload `FARMER` for set match |
| S30 | Calm candlelit close on goodwife | ANCHOR-grade GOODWIFE alt |
| S32 | Family stirring in dim room | both sheets; generic figures |
| S33 | Collage of midnight activities at bed | both sheets; generic faces |
| S34 | Farmer lying awake | ANCHOR (FARMER) |
| S35 | Goodwife half-awake, dream-vision cloud | — |
| S36 | Farmer tending hearth, byre beyond | — |
| S37 | Goodwife praying by candlelight | tiny prayer-book text risk |
| S38 | Neighbour at door + household | neighbour one-off; both sheets for household |
| S39 | Couple silhouette in box-bed | both sheets; silhouetted, faces less critical |
| S43 | Goodwife in candlelit farmhouse | — |
| S44 | Farm family in box-bed | both sheets; faces not clearly visible |

## Batch: GRANDMOTHER

- **Reference sheet(s):** `GRANDMOTHER` (+ `STONE_AGE_FAMILY` when the sleeping family shares the frame).
- **Locked set:** CAVE_SHELTER (and OUTDOOR_NIGHT for the sentinel silhouette).
- **ANCHOR scenes:** **S142** (clean close of GRANDMOTHER waking in pale 5 AM blue) is the elder anchor; **S141** is the sentinel-by-fire anchor with the family pile behind.

| Scene | Descriptor | Flags / extra refs |
|-------|-----------|--------------------|
| S140 | Lone sentinel silhouetted against fire | OUTDOOR_NIGHT; silhouette, pull `GRANDMOTHER` for motif |
| S141 | Sentinel elder awake, family sleeps | ANCHOR; CAVE_SHELTER; + `STONE_AGE_FAMILY` for pile |
| S142 | Grandmother waking, pale 5 AM blue | ANCHOR (elder) |
| S143 | Watching over sleeping family, firelight | multi-character; + `STONE_AGE_FAMILY` |

## Batch: WEHR_LAB

- **Reference sheet(s):** `SCIENTIST` — used for **both** Dr. Wehr and the volunteers (per bible).
- **Locked set:** LAB (1990s sleep lab; dark-room sessions).
- **ANCHOR scenes:** **S47** (empty lab establishing — lock the room first) then **S48** (clear full view of Dr. Wehr — character anchor).

| Scene | Descriptor | Flags / extra refs |
|-------|-----------|--------------------|
| S47 | Empty 1990s sleep-lab establishing | ANCHOR (set); no cast |
| S48 | Dr. Wehr full view in lab | ANCHOR (character); `SCIENTIST` |
| S49 | Hand on light switch | no face; lab set |
| S50 | Volunteer in dark lab | `SCIENTIST` for volunteer; clock dial low risk |
| S51 | Volunteer in total dark, barely visible | `SCIENTIST` for volunteer |
| S52 | Volunteer sleeping with clock | `SCIENTIST`; clock dial low risk |
| S54 | On-screen lab sleep graph (two humps) | diagram, no cast; watch axis labels |
| S55 | Segmented-sleep timeline diagram | setting NONE; keep wordless |
| S56 | Volunteer sitting up awake, dark lab | `SCIENTIST` for volunteer |
| S57 | Close on volunteer's peaceful face | `SCIENTIST` for volunteer |
| S59 | Dr. Wehr noting results by lamplight | `SCIENTIST` |

## Batch: HUNTER_GATHERER

- **Reference sheet(s):** `HG_ELDER_YOUTH`. Use it for style even on generic/unnamed HG figures to keep the group on-model.
- **Locked set:** SAVANNA_CAMP (central fire, open ground, starfield).
- **ANCHOR scenes:** **S78** (golden-daylight full view of HG_ELDER + HG_YOUTH) is the character anchor; **S85** (firelit two-shot at the central fire) is the camp/night anchor; **S135** is a clean SAVANNA_CAMP night establishing anchor.

| Scene | Descriptor | Flags / extra refs |
|-------|-----------|--------------------|
| S78 | Elder + youth, golden daylight | ANCHOR (character); `HG_ELDER_YOUTH` |
| S79 | Modern field study, sensor on wrist | researcher + participant one-off, no recurring cast |
| S80 | Camp of anonymous sleepers, wrist sensors | optional `HG_ELDER_YOUTH` for style |
| S83 | Generic HG adult sleeping under stars | use sheet for on-model adult |
| S85 | Elder + youth around central fire | ANCHOR (camp/night); `HG_ELDER_YOUTH` |
| S95 | HG figures awake/active around fire | generic figures via sheet |
| S96 | HG figures drifting to sleep, thermometer | generic figures via sheet |
| S97 | Pre-dawn frost, HG figures waking | cold pale-blue; generic via sheet |
| S132 | Researchers observing camp, notebooks | researchers one-off (no sheet); camp set |
| S135 | Camp at night, one awake among sleepers | ANCHOR (set); generic via sheet |
| S136 | Watchful figure awake among sleepers | generic figures |
| S139 | Staggered rhythms, protective glowing ring | semi-symbolic over camp; no named cast |

## Batch: STONE_AGE_FAMILY

- **Reference sheet(s):** `STONE_AGE_FAMILY` (members GRUNT, LULA, KIPO) (+ `GRANDMOTHER` when she joins the pile).
- **Locked set:** CAVE_SHELTER (firelit, grass bedding).
- **ANCHOR scenes:** **S117** (clean freshly made grass bed in firelit cave — set anchor) and **S109** (bedding-mat set shot, no cast) lock the cave; **S122** (clean family-pile group shot) is the multi-character anchor.

| Scene | Descriptor | Flags / extra refs |
|-------|-----------|--------------------|
| S106 | Family gathering grasses, daylight | multi-character; `STONE_AGE_FAMILY` |
| S109 | Cave-shelter bedding mat, no cast | ANCHOR (set) |
| S110 | Layered grass bedding close-up | lower-third empty for date overlay; no cast |
| S114 | Lula selecting leaves at a bush | single-character; outdoor, not clearly cave |
| S115 | Insect-proofed glowing bed | bedding/cave arc, no cast visible |
| S116 | Family burning soiled bedding mat | multi-character; `STONE_AGE_FAMILY` |
| S117 | Freshly made grass bed, firelit cave | ANCHOR (set) |
| S121 | Lone stone-age figure shivering on bed | no named cast; use sheet for style |
| S122 | Family huddled pile | ANCHOR (family pile); `STONE_AGE_FAMILY` |
| S123 | Family pile + grandmother tucked in | both `STONE_AGE_FAMILY` + `GRANDMOTHER` |
| S124 | Fire beside huddled sleepers | sleepers generic; cave set |
| S163 | Figure by fire reaching ember + leaf (teaser) | use `STONE_AGE_FAMILY` for styling; no named member |

---

## Batch: NO_CHARACTER (style-only)

85 scenes with no recurring cast. No character sheet — but keep the **art style, palette, and any shared set** consistent by referencing the matching batch anchor where a set is implied (e.g. archive shots → reuse the S20 archive anchor; cave-adjacent → reuse the S117 cave look). Grouped by type:

### Establishing sets / landscapes
- **S06** — Empty cave-floor close-up (evokes CAVE_SHELTER, bare patch, no bedding/fire).
- **S20** — Modern archive desk, stacked books under lamp. **(ARCHIVE set anchor — approve first, reuse for S21–S27.)**
- **S41** — Village night wide establishing.
- **S62** — Village under black night.
- **S65** — Industrial-era street, generic figures.
- **S75** — Off-grid night landscape.
- **S77** — Triptych of three settings, tiny camps.
- **S90** — Equatorial scene, generic single-block sleeper.
- **S91** — European winter night over a cottage.
- **S118** — Border Cave establishing interior (deeper-shadow set, NOT the family CAVE_SHELTER).

### Diagrams & charts (keep wordless — baked-text risk)
- **S64** — Progression of light sources.
- **S67** — Timeline being compressed.
- **S68** — Timeline, midnight gap erased.
- **S69** — Sleep-block bar diagram.
- **S81** — Data readout/screen (year added in edit).
- **S82** — Single solid sleep-block chart.
- **S89** — Branching diagram of sleep paths.
- **S93** — Sensor readout, falling temperature line.
- **S98** — Sleep curve tracking temperature curve.
- **S99** — Human silhouette with internal thermometer.
- **S131** — Staggered sleeping-figures diagram.
- **S133** — Layered sleep-timeline chart.
- **S134** — Horizontal bar with glowing sliver (figure added in edit).

### Icons & symbolic
- **S28** — Divided night sky.
- **S58** — Glowing aura around resting head.
- **S60** — Lightbulb object/symbol.
- **S63** — Anonymous hands closing shutters (no identifiable cast).
- **S61** — Light vs darkness.
- **S66** — Clock/bulb symbol.
- **S72** — Spinning globe.
- **S73** — Cracking painting.
- **S86** — Crossed-out siesta/hammock icon.
- **S87** — Split diaries vs wrist sensor + question mark.
- **S92** — Sleeper split in two halves (biphasic).
- **S94** — Crescent-moon-and-bed icon, red circle-slash.
- **S100** — Sleeping body cooling, blue glow.
- **S101** — Sleeper in cool vs warm room.
- **S103** — Crossed-out caveman myth.
- **S104** — Figure on cold stone, heat-loss concept.
- **S105** — Ill figure on cold ground.
- **S137** — Young vs old, glowing internal clocks.
- **S138** — Teenager awake vs elder waking pre-dawn.
- **S144** — Warm reveal of restless night-waker.
- **S162** — Corridor of glowing doors.

### Object close-ups
- **S08** — Lantern in the dark.
- **S15** — Hourglass on mantel, ember light (FARMHOUSE dressing).
- **S22** — Old diaries/records on desk (text small/illegible).
- **S23** — Magnifier over page (baked-text risk on enlarged phrases).
- **S24** — Parchment close-up (high baked-text risk, cursive).
- **S25** — Stack of documents.
- **S26** — Documents/map/globe (baked-text risk, many languages).
- **S27** — Scroll + Greek vase (label added in edit).
- **S31** — Candle and clock (clock text risk minimal).
- **S42** — Empty palm on blanket.
- **S45** — Sleeping face beside 3 AM clock (drawn dial, low risk).
- **S53** — Wall calendar, flipping weeks (baked text/numbers risk — keep generic).
- **S71** — Closing book (baked title risk — overlay in edit).
- **S74** — Map with magnifier.
- **S76** — World map with pins (place names as overlay).
- **S84** — Glowing clock close-up (keep numerals vague/absent).
- **S102** — Woven bed on a light pedestal.
- **S108** — Hands compacting a sleeping mat.
- **S111** — Macro green leaves on bedding.
- **S112** — Wild-quince leaf sprig on mat.
- **S113** — Magnified leaves repelling insects.
- **S119** — Grass bedding over ash bed (Border Cave context).
- **S120** — Ash-and-grass bedding at dawn (lower-third empty for overlay).
- **S125** — Fire smoke/insects, glow to tree line (CAVE_SHELTER-adjacent).
- **S161** — Hearth and lantern, cozy closing beat.
- **S164** — End-card wreathed in smoke (next-story teaser).

### Montages
- **S150** — Generic night-wakers across eras.
- **S151** — Midnight activities across the ages (warm).
- **S156** — Light-lineage (phone, bulb, gas lamp, fire).

### Transitions
- **S07** — Fading footprints, bed into dark corridor.
- **S46** — Doorway from farmhouse into lab (bridges FARMHOUSE → LAB).

### Threat / outdoor-night atmosphere
- **S126** — Early dogs outside sleeping group (animals only).
- **S127** — Glowing predatory eyes in tree line.
- **S128** — Vulnerable lone sleeper (generic).
- **S129** — Unconscious sleeper, looming shadow.
- **S130** — Whole camp asleep, predator silhouette.

### One-off minor figures (lock a one-line descriptor so they regenerate consistently if reused)
- **S21** — *The Historian:* middle-aged archivist, tweed/cardigan, reading glasses, at the ARCHIVE desk under the lamp. (Reuse this exact descriptor across the archive sequence.)
- **S40** — *The Period Physician:* older man in dark period coat, in a modest room (NOT the locked FARMHOUSE).
- **S70** — *Three generations:* generic grandparent/parent/child trio, plain modern dress.
- **S88** — *Two Scholars:* a pair of robed academics debating, with a symbolic scales prop.
- **S107** — *The Archaeologists:* 1–2 excavators in field gear at the Sibudu rock-shelter dig.

> **Descriptor cross-references** (these scenes are *counted in their own batches* — listed here only to lock the minor figure's look, not re-assigned):
> - *The Field Researcher* (**S79** & **S132**, assigned in the **HUNTER_GATHERER** batch): modern field scientist in light khakis with notebook/tablet and wrist-sensor kit — read as the same study in both.
> - *Generic symbolic sleeper* (**S92** & **S103**, listed under **Icons & symbolic** above): anonymous neutral figure for the biphasic / caveman-myth concepts; no fixed identity needed.

## Coverage check

**Total = 164** (every id S01–S164 appears exactly once — verified). S55 lives in WEHR_LAB; S79 & S132 in HUNTER_GATHERER; the minor-figures section cross-references them without re-counting.

| Category | Count |
|----------|------:|
| VIEWER | 18 |
| GOODWIFE_FARMER | 22 |
| GRANDMOTHER | 4 |
| WEHR_LAB | 11 |
| HUNTER_GATHERER | 12 |
| STONE_AGE_FAMILY | 12 |
| NO_CHARACTER | 85 |
| **Total** | **164** |
