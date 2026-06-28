# Generation Playbook — What Did Ancient Humans Get High On?

106 scenes, grouped into batches. Generate **batch by batch**, not in script order —
this keeps each character/set consistent. For every batch: make the **anchor** image
first, approve it, then generate the rest of that batch while uploading the anchor as a
reference each time. Always 16:9. Save keepers as `scenes/<id>.png`.

## Batch summary

| Batch file | Scenes | Count | Anchor | Reference |
|-----------|--------|-------|--------|-----------|
| BATCH_VIEWER_AND_APE | MODERN_VIEWER + drunken-monkey | 13 | S01, S05 | upload anchor each scene |
| BATCH_ALCOHOL_SITES | Raqefet, Göbekli, Jiahu, Georgia | 20 | S17, S25, S31, S36 | one anchor per sub-set |
| BATCH_PLANTS | betel, coca/Andean, poppy | 14 | S47 (Andean) | anchor + locked descriptor |
| BATCH_SMOKE | Pamir, Scythian, tobacco/Americas | 18 | S57, S66, S71, S75 | one anchor per sub-set |
| BATCH_NO_CHARACTER | style-only: objects, montages, symbols | 41 | — (no anchor) | style string only |
| **TOTAL** | | **106** | | |

## Exact scene assignment (no scene appears twice)

- **VIEWER_AND_APE (13):** S01, S03, S05, S06, S07, S08, S09, S10, S12, S93, S95, S99, S101
- **ALCOHOL_SITES (20):** S17, S18, S19, S20, S21, S22, S25, S26, S27, S28, S29, S31, S32, S33, S34, S35, S36, S37, S38, S39
- **PLANTS (14):** S42, S43, S44, S45, S46, S47, S48, S49, S50, S51, S52, S53, S54, S55
- **SMOKE (18):** S57, S58, S59, S60, S61, S62, S63, S64, S65, S66, S67, S68, S70, S71, S72, S73, S75, S76
- **NO_CHARACTER (41):** S02, S04, S11, S13, S14, S15, S16, S23, S24, S30, S40, S41, S56, S69, S74, S77, S78, S79, S80, S81, S82, S83, S84, S85, S86, S87, S88, S89, S90, S91, S92, S94, S96, S97, S98, S100, S102, S103, S104, S105, S106

Check: 13 + 20 + 14 + 18 + 41 = 106 ✓

## Recommended generation order
1. **NO_CHARACTER** first (41) — no consistency needed, builds momentum and your style lock.
2. **VIEWER_AND_APE** — locks the modern "you" + the ape (appear repeatedly).
3. **ALCOHOL_SITES** → **PLANTS** → **SMOKE** — one historical set at a time.

## Rules (same as the sleep project)
- 16:9 always, never 1:1.
- No baked text/numbers/labels in any image — add overlays in editing.
- Keep the locked character descriptors (in PROMPTS.md visual bible) identical across a batch.
- Anchor first → approve → then the rest of the batch with the anchor uploaded.
