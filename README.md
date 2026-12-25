# Cinematic Atlas

Original, code-built films and moving artwork credited to Fear1ess Amb1t1on Productions.

## The Aurora Passage

The first release is a 24-second 3D film. A sailcraft crosses Ember Coast, Jade Narrows and an aurora-lit sea. The program generates its terrain, sailcraft, water, skies, camera paths and instrumental score. The 1600 × 900 remaster adds a mirrored camera pass for animated water reflections, richer cloud and aurora lighting, and softer transitions between its three scenes. The finished video and stills carry the signature `Fear1ess Amb1t1on Productions` on the bottom right.

[Watch or download the premiere](docs/media/The-Aurora-Passage.mp4).

![A sailcraft crosses a violet sea under ribbons of green aurora.](docs/media/aurora-passage.webp)

The browser gallery lives in `docs/`. Its [GitHub Pages settings](../../settings/pages) use `main` and `/docs` as the publishing source. To view the site and its catalog locally, run this command and open [localhost:8000](http://localhost:8000).

```bash
python3 -m http.server 8000 --directory docs
```

## Re-render the film

The production source is in `production/aurora-passage/`. It needs Python 3, NumPy, Pillow, FFmpeg and an EGL/OpenGL ES 3 implementation. Mesa works in a headless environment. Install URW Z003 for the cursive signature, DejaVu Sans Mono for the small copyright line and optionally Cormorant Garamond for the title. The `ATLAS_SCRIPT_FONT`, `ATLAS_TITLE_FONT` and `ATLAS_MONO_FONT` environment variables accept alternate font paths.

```bash
python3 -m pip install numpy Pillow
python3 production/aurora-passage/render.py docs/media
```

The command writes 1600 × 900 H.264 video with stereo AAC audio and four signed WebP frames. Use `--stills` for stills only or `--sample 10.8` for one signed PNG at a given timestamp.

## Add a release

Put gallery-ready media under `docs/media/` and an interactive piece under `docs/experiences/<id>/`. Add the production source under `production/<id>/`. Insert the catalog item in `docs/catalog.json` and use a unique `id` with a consecutive `release` number for each primary release. Film stills can accompany a release without a release number. The `featured` field selects the main artwork. Each item has a `category` and a display `mode`.

| Category | Display mode |
| --- | --- |
| `film` | `video` |
| `motion-photo` | `video` or `image` |
| `animation` | `video` or `experience` |
| `graphic` | `video`, `image` or `experience` |
| `still` | `image` |

Add a signed thumbnail, summary, alternative text and the credit to each catalog item. For video, use browser-compatible MP4 with stereo audio and add music or sound captions when appropriate. Verify the media opens after deployment and link directly to it using `#work/<id>`.

## Credits and rights

Signature and presentation credit © 2026 Fear1ess Amb1t1on Productions. All rights reserved in the protectable artwork and code. The film and score were produced with AI assistance. Third-party fonts retain their own licenses in [docs/fonts](docs/fonts).
