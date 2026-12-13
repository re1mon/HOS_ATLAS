# HOS ATLAS — Visual Reference Intelligence

![HOS ATLAS presentation](docs/screenshoots/HOS_ATLAS_EAGLE.gif)

HOS ATLAS is a local AI tagging system for Eagle. It analyzes reference images and proposes searchable tags for visual properties such as media type, art medium, lighting, face contrast ratio, composition, depth of field, palette, mood, environment, and shape hierarchy.

The core workflow is:

1. Select images in Eagle.
2. Click **Create AI tags**.
3. Review the proposed tags.
4. Click **Apply to Eagle**.
5. Search the library with Eagle’s normal search field.

Image analysis runs locally through the portable runtime and Qwen vision model. ATLAS does not send image data to a cloud service.

## Release packages

The project produces two separate packages:

- `HOS_ATLAS_1.0.0.eagleplugin` — the Eagle extension submitted to Eagle Plugin Center.
- `HOS_ATLAS_Runtime_1.0.0` — the separate local runtime, model, vocabulary, and license notices.

The Eagle plugin does not contain the multi-gigabyte runtime. The user downloads both packages and selects the runtime folder from the plugin.

## End-user setup

### 1. Install the plugin

Install `HOS_ATLAS_1.0.0.eagleplugin` through Eagle. The plugin package contains only:

```text
manifest.json
index.html
logo.png
```

### 2. Configure the runtime

Open **ATLAS Tagging** in Eagle and click **Choose Runtime Folder**. Select the root of `HOS_ATLAS_Runtime_1.0.0`, containing:

```text
atlas_runtime.json
atlas_lab\server.py
third_party\python\python.exe
third_party\ollama\ollama.exe
models\
```

Click **Choose Cache Folder** and select a writable location for ATLAS job state and analysis cache. The runtime and cache can be placed on another drive, such as `G:`.

### 3. Start the engine

Click **Start server**. The status indicator is:

- Red — unavailable.
- Yellow — starting or checking.
- Green — ready.

ATLAS starts its local bridge and Ollama only when needed. It does not require an always-running background service. Click **Stop engine** when finished.

## Tagging images

Use the scope controls in the plugin:

- **Add Selected** — add the images currently selected in Eagle.
- **Current folder** — use the current Eagle folder.
- **Full library** — use the complete Eagle library.
- **Clear selection** — remove the current selection from the review list.

Individual images can be removed before analysis. Selection and preview do not change Eagle.

Click **Create AI tags** to analyze the selected images. Review the thumbnails, existing Eagle tags, and proposed ATLAS tags. Click **Apply to Eagle** only after reviewing the results. Existing Eagle tags are retained.

After application, use Eagle’s normal search field to find images by the new tags. No separate search window or permanently running AI model is required.

## Tag categories

Depending on the visible evidence, ATLAS may propose:

- Media type: photography, film frame, painting, illustration, graphic design, and related categories.
- Art medium and style: oil painting, watercolor, collage, realistic, impressionistic, surreal, and related visible classifications.
- Lighting: high, medium, or low key; high, medium, or low contrast; natural, soft, hard, overcast, backlight, and related descriptions.
- Face contrast ratio: production-style labels such as `1:1`, `1.5:1`, `2:1`, `3:1`, or `4:1` when a usable face is detected.
- Camera and composition: shot size, eye level, centered or diagonal composition, rule of thirds, depth of field, and lens-related classifications.
- Visual design: palette, environment, materials, mood, foreground framing, and shape hierarchy.

Face contrast is measured between the light and shadow sides of a detected face. It is not a global image-contrast measurement. If a usable face is not detected, ATLAS does not invent a face-ratio tag. Unsupported fields remain unknown rather than being guessed.

## Cache and reprocessing

ATLAS stores analysis results in the selected cache folder. Results are keyed by image content hash, model, and prompt version.

- New images are eligible for analysis.
- Unchanged images can reuse cached results.
- Changed images receive a new content hash and are analyzed again.
- **Clear Cache** forces fresh analysis.
- The cache does not copy or modify the original Eagle images.

If a job is interrupted, start the server again and use the saved job state to resume when available. The progress counter shows completed items in the current job.

## Privacy and local storage

- The runtime location is selected by the user.
- The cache location is selected by the user.
- Ollama models and temporary runtime files stay inside the selected runtime location.
- Image analysis is performed locally.
- Usernames, Eagle library paths, and personal cache data are not included in the plugin submission package.
- Third-party license and notice files must remain in the runtime package.

## Troubleshooting

### The status stays on “Checking”

1. Click **Stop engine** if it is enabled.
2. Click **Restart server**.
3. Confirm that the runtime folder contains the required paths above.
4. Confirm that the cache folder is writable.

The bridge uses the ATLAS-specific local address `127.0.0.1:18765`; it does not depend on an external service.

### “Failed to fetch”

The local bridge is not reachable. Start the server, wait for the indicator to turn green, and retry.

### No tags are proposed

The model may not have found enough visible evidence, or the image may already have a cached result. Use **Clear Cache** only when a fresh analysis is needed.

### A result cannot be applied

Keep Eagle open, confirm that the original item still exists in the current library, and retry. ATLAS does not apply tags to an item it cannot resolve safely.

## Developer workflow

Keep source, tests, configuration, vocabulary, documentation, and release tooling in Git. Do not commit the Eagle library, cache, generated reports, local runtime/model copies, or personal calibration files; the project `.gitignore` excludes them.

## Licensing

The HOS ATLAS source code is licensed under the MIT License. The portable runtime includes separate third-party license and notice files; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). The Qwen2.5-VL-3B model remains subject to its own Qwen license.

Run the automated tests from the project root:

```powershell
python -m unittest discover -s tests -q
```

Build the Eagle submission package without rebuilding the large runtime:

```powershell
.\scripts\prepare_atlas_release.ps1 -PluginOnly
```

The output is:

```text
output\releases\HOS_ATLAS_1.0.0.eagleplugin
```

When a complete runtime release is available, the split release can also be rebuilt with:

```powershell
.\scripts\prepare_atlas_release.ps1 -CreateZip
```


