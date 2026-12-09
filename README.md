# Aden Creative Lab — Educational Model Studio

## New in v0.5: four-toolhead Fidel boards for the Snapmaker U1
`fidel.py` builds learning boards for the Ge'ez script (Fidel). Each board prints as four bodies, one per U1 toolhead: plate, consonant, vowel mark, and Latin label. Where a vowel form adds a mark to the base letter, the mark is split out and printed in its own colour; where the form reshapes the letter, the cell shows a 1–7 dot order key instead. Across all 33 basic rows, 79 of 198 vowel forms split cleanly. Method, data and limits: `docs/FIDEL_METHOD.md`. Sponsored-printer test plan: `docs/U1_TEST_PLAN.md`.

```sh
python -c "import fidel; fidel.export(['ሀ','ለ','ሐ','መ'], 'out', 'my-board')"
python -m unittest -v
```
Sample files: `docs/fidel/`. No slicer run or physical print yet.

Local proof of concept for bilingual educational relief plaques, using genuine font outlines, parametric dimensions, contrasting material colors, and printable geometry. Proposed project for Aden Community Ventures LLC. No AI model integration yet: generation is deterministic.

## Run on Windows or Ubuntu
Install Python 3.10+ and Noto Sans Ethiopic (https://fonts.google.com/noto/specimen/Noto+Sans+Ethiopic) locally. No fonts are bundled. Restart Python after installing the font; if needed set ADEN_ETHIOPIC_FONT to the local .ttf path (PowerShell: `$env:ADEN_ETHIOPIC_FONT='C:\path\NotoSansEthiopic-Regular.ttf'`; Bash: `export ADEN_ETHIOPIC_FONT=/path/font.ttf`).

```sh
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Ubuntu: source .venv/bin/activate
python -m pip install -r requirements.txt
python studio.py
```
Open http://127.0.0.1:8765 in your browser. Server binds only to loopback. Stop with Ctrl+C. Use one of the presets or enter text, adjust dimensions and generate; drag preview to rotate and scroll to zoom. Export STL (single unified solid) or 3MF (two touching material bodies in a component assembly). Assign physical filament slots in your slicer. STL dimensions are in mm.

## Evidence and limits
Three examples in `examples/` were generated from the engine and tested with trimesh: each STL was watertight, consistently wound and positive volume; both component meshes for each 3MF passed watertightness and winding checks; all 3MF ZIP archives passed integrity checks. No physical printing, slicer import or browser interaction testing yet. Some fonts may not cover mixed scripts; unsupported glyphs produce an error. No minimum printable feature thickness guarantee. Inspect in slicer before printing. No child-safety certification; prototypes are not infant toys. No external APIs or AI claims. This MVP supports relief plaques only, not arbitrary toy geometry.

## Sponsorship roadmap
1. Validate 3MF imports and color assignments in Snapmaker Orca / Bambu Studio.
2. Add bilingual two-line layouts, larger alphabet teaching tiles and modular educational templates.
3. Implement optional AI-assisted model specification with validation and constrained geometry.
4. Test on actual hardware, measure dimensional accuracy and publish case study after agreeing on terms.
5. Conduct appropriate safety evaluation before any child use or distribution.

Released under the MIT License (see LICENSE). Dependencies have their own licenses.

## Phase 2 — v0.2 educational model library
Select a template in the browser. The existing preview and export controls work across the six relief-board templates. Suggested dimensions are loaded automatically.

| Template | Input example |
| --- | --- |
| Text plaque | ሰላም |
| Alphabet tiles board | ሀ ለ ሐ መ ሠ ረ |
| Bilingual vocabulary | ቤት\|HOUSE |
| Counting and addition | 3+2 (each operand 0–5) |
| Geometry identification | SHAPES (custom heading) |
| Ethiopian-inspired elevation | ADDIS (custom heading) |

The boards are fixed relief designs, not detachable tiles or 3D architectural replicas. The facade is a stylized concept, not a surveyed heritage reconstruction. All examples are in `examples/phase2/`. Run `python -m unittest -v test_library` to check mesh topology, export structure and invalid input handling. 3MF includes two material bodies; physical filament mapping is slicer-dependent. No physical print or child-safety validation has been done. Do not give these prototypes to infants. The generator is deterministic, not an AI model.

## Phase 3 — v0.3 local AI design assistant
Start Ollama on the **same host** as the studio, with its standard loopback API on port 11434. No cloud provider, API key or paid service is needed. The default model is `qwen3.5:4b`; choose an already installed model that supports structured JSON output with `ADEN_OLLAMA_MODEL`.

```bash
ollama list
# In a separate terminal, if Ollama is not already running:
ollama serve
# In the project terminal (virtual environment activated):
export ADEN_OLLAMA_MODEL=qwen3.5:4b
python studio.py
```

If the selected model is not installed, `ollama pull qwen3.5:4b` downloads it (requires disk space and internet). On Windows/WSL, run the studio and Ollama in the same networking environment, or use WSL mirrored networking with the Windows Ollama loopback endpoint accessible. This version intentionally does not accept arbitrary remote API URLs.

Try `Create a bilingual house vocabulary board, navy and gold, 160 mm wide` or `የአማርኛ ፊደላት ሀ ለ ሐ መ ሠ ረ ለመማር ሰሌዳ አዘጋጅ`. The assistant selects one of six supported templates and returns editable model fields. Output is schema-validated, low-contrast palettes are replaced, and invalid model responses get one retry. Review the content, especially translations, before printing. Manual operation remains available if Ollama fails. The model does not generate arbitrary geometry or execute code.

Every preview and export now checks finite vertices, nondegenerate triangles, closed edges, consistent orientation, positive signed volume and agreement with the analytic source volume. Checks use float32 coordinates to catch STL precision issues. These are limited geometric checks, not comprehensive self-intersection, minimum-feature or physical safety certification. Narrow-detail warnings are conservative. The 3MF encodes two material colors, not automatic physical spool mappings.

Run `python -m unittest -v` for the 10 automated tests. `python browser_smoke.py` is optional and requires Playwright and Chromium (`CHROMIUM_PATH` can override the executable). See PHASE3_TESTS.txt. AI tests use simulated structured responses; live inference and Amharic prompt accuracy have not been verified. No paid development services used. No physical printing or slicer tests yet.

## Phase 4 public release candidate

Open `docs/index.html` for the standalone six-sample portfolio and read `RELEASE.md` for architecture, limitations, release gates and free GitHub Pages setup. Manufacturer-specific drafts are in `sponsorship/`. Generate the public demo with `python build_public.py`. Local AI and custom geometry remain in the original local studio.

### AI reliability
The local adapter corrects bounded numeric dimensions and reports adjustments. If inference fails, a deterministic parser supports simple addition, alphabet, shapes, architecture, explicit bilingual pairs and explicit plaque text. Fallback is labeled and unsupported requests are rejected. Review every specification before export.
