# HOS ATLAS — Third-Party Notices

This file records the main components used by the portable ATLAS runtime. The complete license and notice files are distributed inside the runtime package under `third_party\` and must remain there.

## Runtime components

| Component | Version | Distribution note |
| --- | --- | --- |
| Python embeddable runtime | 3.10.11 | Python Software Foundation license; see `third_party\python\LICENSE.txt`. |
| Ollama standalone runtime | 0.40.22 | Ollama source is MIT licensed; the bundled Ollama directory contains additional dependency notices. |
| Pillow | 11.3.0 | License text is included in the Pillow package metadata. |
| NumPy | 2.2.6 | License text is included in the NumPy package metadata. |
| OpenCV headless | 4.10.0.84 | Apache and third-party notices are included in the OpenCV package metadata. |
| Qwen2.5-VL | 3B model | The official Qwen Research License is bundled at `licenses\QWEN_RESEARCH_LICENSE.txt`. Review its non-commercial terms before redistribution. |

## Distribution rule

The Eagle plugin package contains only ATLAS UI files and does not bundle these runtime components. The separate runtime package contains the binaries, Python packages, model files, and their notices.

This inventory is not legal advice. Preserve the bundled notices and verify the current license terms when changing versions or models.

## Project license

The HOS ATLAS source code is licensed under the MIT License in the repository’s top-level `LICENSE` file. This project license does not replace or alter the licenses governing the bundled runtime, dependencies, or Qwen model.
