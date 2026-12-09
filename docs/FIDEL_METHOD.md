# Fidel boards: method, data and limits

## What the generator does
`fidel.py` builds a learning board for 1–5 rows of the Fidel (the Ge'ez script used for Amharic and Tigrinya). Each row is one consonant in its seven vowel orders. The board is four separate, touching solid bodies, one per U1 toolhead:

| Toolhead | Body | Contents |
| --- | --- | --- |
| T1 | plate | 2.4 mm base plate |
| T2 | letter | consonant body, 1.6 mm relief |
| T3 | vowel | split vowel marks and order-key dots, 1.6 mm relief |
| T4 | label | Latin transliteration, column headers, title, 1.0 mm relief |

`u1_3mf()` writes one object with four parts and a `Metadata/model_settings.config` that sets part N to extruder N. That is the per-part key Snapmaker Orca's 3MF loader reads (`src/libslic3r/Format/bbs_3mf.cpp`, checked against Snapmaker/OrcaSlicer at commit 5e55489, Dec 1 2026). The file has not yet been opened in Snapmaker Orca itself.

## How a vowel mark is split
For each vowel form, the outline of the base (1st-order) letter is subtracted from the vowel form's outline, using the same font and scale:

1. Try rigid horizontal shifts of −1 to +1 mm (no scaling, so nothing is stretched to fit).
2. Reject if more than 1 % of the base letter is missing from the vowel form: the vowel was made by reshaping the letter, not by adding to it.
3. Keep fragments over 0.5 mm²; accept only if exactly one remains.
4. The mark must survive erosion by half a 0.4 mm nozzle width and be 3–45 % of the vowel form's area.

Accepted marks print in T3. Every other cell gets an order key of 1–7 dots in T3 instead.

## Coverage across the whole Fidel (Noto Sans Ethiopic Bold, 22 mm glyphs)
`fidel.coverage()` runs the split on all 33 basic rows × 6 vowel forms. Raw results: `evidence/fidel-split-coverage.csv`.

| Order | Vowel | Clean splits (of 33) |
| --- | --- | --- |
| 2 | u | 28 |
| 3 | i | 21 |
| 4 | a | 1 |
| 5 | e | 18 |
| 6 | ə | 8 |
| 7 | o | 3 |
| **All** | | **79 of 198 (40 %)** |

118 of the 119 rejections are "letter reshaped". The 4th (a) and 6th (ə) orders mostly change a leg or stroke rather than adding a mark, so the dot key is the honest representation there.

## Geometry checks (every export)
Each body is checked for closed edges, consistent winding, positive volume and a volume that matches its outline × height (`validation.py`). Area narrower than a 0.4 mm nozzle is reported per body; on the sample boards it is under 0.3 % (rounded corners). `test_fidel.py` covers the four-part 3MF, body overlap, plate size and known clean/reshaped letters.

## Not yet verified
- No slicer run: filament per toolhead, print time and tool-change count are not measured. `evidence/toolchange-estimate.json` is a geometry-only estimate (about 14 tool changes per board at 0.2 mm layers, best case).
- No physical print, so mark-to-letter alignment, colour adhesion and legibility at 22 mm are untested.
- Results depend on the font. Another Ethiopic font will give different coverage.
- Not tested with learners. Not a toy; not for children under 3.
