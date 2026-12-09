# Release candidate v0.4

Public demo: open `docs/index.html` directly, or serve it on GitHub Pages. No external scripts, server, credentials, or paid APIs are necessary. It previews six validated sample meshes, permits rotation/zoom and preview-only color changes, and exports the original pre-generated STL and 3MF files. The full local application still supports custom text, dimensions, geometry validation and optional Ollama.

## Architecture
- `studio.py`: local loopback HTTP service, mesh construction, STL and 3MF serialization.
- `library.py`: six parametric templates.
- `validation.py`: float32-welded edge topology, winding, positive volume and source volume checks.
- `ai.py`: optional local structured Ollama output; validation and retry. No executable AI output.
- `build_public.py`: static portfolio generator, using the same validated geometry.
- `docs/index.html`: self-contained static site. No AI inference or arbitrary geometry generation in public mode.

## Release steps
1. Review source and decide the license before publishing; no license was selected on the owner's behalf.
2. Create an empty public repo at https://github.com/new named `aden-creative-lab` (no initial README).
3. From the extracted project folder, run `git init -b main`, `git add .`, `git commit -m "Aden Creative Lab v0.4"`, `git remote add origin https://github.com/Binyam-dev/aden-creative-lab.git`, `git push -u origin main`. Use your actual GitHub username if different.
4. Under Settings > Pages select GitHub Actions. Run Publish static portfolio manually after checks pass. GitHub Pages is free for public repositories; no paid hosting is required. Never expose the local Ollama or Python service to the public internet.
5. Check the published demo in a real browser: select every sample, rotate, zoom, download both formats, and verify mobile layout. Use the real URL in sponsorship applications only after it loads successfully.

## Limitations
No physical printer, actual slicer compatibility, or live Ollama inference has been validated. Browser navigation was blocked in the build environment; release remains gated on real browser acceptance. Prototype models are not certified children's toys. Do not use them with infants. No sponsorship is guaranteed.

## Local release verification (2026-12-03)
10 regression tests and local browser smoke test passed. Public demo passed six sample selections, twelve actual file downloads, rotation, zoom, reset and mobile width checks. Live Ollama models failed structured output validation; AI remains experimental. Private sponsorship drafts excluded from public source. No open-source license selected yet.

## v0.5 — Fidel boards for the Snapmaker U1 (2026-12-09)
- `fidel.py`: four-body Fidel boards (plate, letter, vowel mark, label), 3MF with parts assigned to toolheads 1–4, per-body STL.
- Vowel-mark split measured across the whole Fidel: 79 of 198 vowel forms (`evidence/`).
- `docs/index.html` is now the Fidel project page; the earlier two-colour library moved to `docs/demo.html`.
- MIT License.
- `test_fidel.py`: 7 new tests; 22 in total.
Not yet: Snapmaker Orca slicing, physical print, learner testing.
