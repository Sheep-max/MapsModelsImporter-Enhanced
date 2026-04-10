# Maps Models Importer (Enhanced) v0.5.0

<p align="center">
  <b>Import 3D terrain models from Google Maps / Google Earth into Blender (For Technical Research Only)</b><br>
  <a href="README_CN.md">🇨🇳 中文文档</a>
</p>

> **This project is an enhanced fork of [MapsModelsImporter](https://github.com/eliemichel/MapsModelsImporter) by [Élie Michel](https://github.com/eliemichel).**
> Thanks to the original author's pioneering work, making technical research on extracting 3D data from web map services possible.

---

## ⚠️ Disclaimer & Legal Notice

### Critical Risk Warning (Must Read)

**This tool is intended solely for technical research and personal non-commercial learning. It is strictly prohibited to use it for any activity that may violate laws, regulations, Google's Terms of Service, or infringe upon intellectual property rights.** Users assume all risks associated with use, including but not limited to:

1. **Terms of Service Violation Risk**: Capturing rendering data from Google Maps / Google Earth using RenderDoc may violate Google's official [Terms of Service](https://policies.google.com/terms). Google's map data, 3D models, and satellite imagery are protected by copyright and applicable laws. Unauthorized capturing or extraction may trigger Google's anti-abuse mechanisms.

2. **Copyright Infringement Risk**: All exported 3D models, textures, and terrain data are the intellectual property of Google and its data providers. **It is strictly prohibited to use exported data for commercial purposes, public distribution, resale, redistribution, or any profit-generating activities.** Even for personal non-commercial learning, users must strictly comply with copyright laws and must not infringe upon any third-party rights.

3. **Account Security Risk**: Frequent or large-scale frame capture activities may be identified by Google as abnormal behavior, resulting in browser session restrictions or Google account suspension.

4. **Data Security Risk**: RenderDoc frame capture files (.rdc) may contain sensitive information from the browser session (e.g., cookies, session tokens). **Do not publicly share, upload, or distribute .rdc files** to avoid sensitive information leakage.

### Developer Statement

- The developers of this tool **do not encourage, support, or induce** any behavior that violates laws, regulations, or Google's Terms of Service
- This tool is solely a technical research project demonstrating GPU frame capture data parsing and visualization techniques. **No guarantees of functionality, stability, or legal compliance are provided.** All risks are assumed entirely by the user
- The developers **bear no responsibility** for any direct or indirect losses caused by the use of this tool (including but not limited to account suspension, legal disputes, or data breaches)
- If users incur legal liability due to improper use of this tool, they bear full personal responsibility, with no association to the developers

### Compliant Use Cases (Examples Only)

- **Academic Research**: Theoretical research on computer graphics, WebGL/D3D11 rendering pipelines, and GIS data visualization (data sources and usage restrictions must be cited in research outputs)
- **Personal Learning**: Understanding the technical principles of tile map systems, 3D model extraction and parsing to improve technical skills (limited to local personal use only; extracted data must not be distributed)
- **Emergency Technical Validation**: Preliminary concept verification for disaster assessment or urban planning (authorized data from official channels such as [Google Maps Platform](https://developers.google.com/maps) or [Cesium](https://cesium.com/) must be obtained before use in actual projects)

**Important: If you need 3D map data for commercial or public projects, please obtain it through official authorized channels such as [Google Maps Platform](https://developers.google.com/maps) or [Cesium](https://cesium.com/) to ensure legal compliance.**

---

## Comparison with Original

| Feature | Original v0.4.1 | Enhanced v0.5.0 |
|---------|-----------------|-----------------|
| **RenderDoc** | 1.13 only | **1.13 ~ 1.43 all versions** |
| **Blender** | 2.83 ~ 3.x | **4.0 ~ 5.1+** |
| **Engine** | Single (Py3.9) | **Dual-engine** (Py3.9 + Py3.11) |
| **renderdoc.pyd** | v1.14 prebuilt | v1.14 + **v1.43 self-compiled** |
| **API Compat** | None | **9 API changes auto-adapted** |
| **LOD Handling** | None (import all) | **Tiered filtering + auto-fill** |
| **Deduplication** | None | **Exact position dedup** |
| **Collection Grouping** | None | **Auto-group by LOD level** |
| **Texture Protection** | None | **Auto-downscale oversized textures** |
| **Import Speed** | ~446s | **~30s (15x faster)** |
| **Status Feedback** | None | **Import complete/fail popup** |
| **Chrome Capture** | Manual config | **One-click bat script (all versions)** |

---

## Chrome GPU Capture Tool

### File Location

```
Chrome_GPU/Chrome_GPU_Debug_Launcher.bat
```

### Two Modes

| Mode | Supported Versions | Description |
|------|-------------------|-------------|
| **[1] Universal (Recommended)** | **RenderDoc 1.13 ~ 1.43** | Works with all versions. Requires running RenderDoc as Administrator |
| [2] Legacy | RenderDoc 1.13 ~ 1.26 | Classic mode, no admin required. Does NOT work with 1.27+ |

### Tested Compatibility

| RenderDoc | Universal | Legacy | Notes |
|-----------|:---------:|:------:|-------|
| **1.13** | ✅ | ✅ | Both modes work |
| **1.15** | ✅ | ✅ | Both modes work |
| **1.20** | ✅ | ✅ | Both modes work |
| **1.23** | ✅ | ✅ | Both modes work |
| **1.24** | ✅ | ✅ | Both modes work |
| **1.25** | ✅ | ✅ | Both modes work |
| **1.26** | ✅ | ✅ | Both modes work |
| **1.27** | ✅ | ❌ | Universal only from 1.27+ |
| **1.30** | ✅ | ❌ | |
| **1.31** | ✅ | ❌ | |
| **1.32** | ✅ | ❌ | |
| **1.43** | ✅ | ❌ | |

> **Always use option 1 (Universal)** — it works with all tested versions.
> If you're using RenderDoc 1.13~1.26 and prefer not to run RenderDoc as Administrator, Legacy mode is available.

### How Universal Mode Works

Sets environment variables and Chrome launch parameters to resolve RenderDoc 1.14+ injection compatibility with Chrome GPU processes (for technical research only, not intended to bypass any security restrictions):

```batch
:: Key env vars — disable D3D11 debug layer to prevent injection crash
set RENDERDOC_DISABLE_D3D11_DEBUG_LAYER=1
set RENDERDOC_DISABLE_API_VALIDATION=1
set RENDERDOC_HOOK_EGL=0

:: Key Chrome flags — disable sandbox and code integrity checks (local testing only)
--no-sandbox
--disable-gpu-sandbox
--disable-features=RendererCodeIntegrity,GpuSandboxStartEarly
--gpu-startup-dialog          ← pops up PID dialog for injection
--disable-direct-composition=1
```

### Usage Steps (For Local Technical Research Only)

1. **Double-click** `Chrome_GPU_Debug_Launcher.bat`, select `1` (Universal)
2. Chrome shows GPU dialog → **do NOT click OK**, note the PID
3. Open RenderDoc (**run as Administrator**) → `File` → `Inject into Process`
4. Refresh list, find `chrome.exe` with the matching PID (the one with `--type=gpu-process`)
5. Click `Inject` → wait for "Injection succeeded"
6. Return to Chrome dialog → **click OK**
7. Open [Google Earth Web](https://earth.google.com), navigate to target location (for local observation only)
8. **Keep the view moving**, click `Capture Frame` in RenderDoc or press `F12` (capture only a few frames for research)
9. Save `.rdc` file (valid files should be > 50MB). **Store locally only, never share publicly**

---

## Architecture

```
┌──────────────────────────────────────────────────┐
│              Blender Add-on Layer                  │
│  operators.py ── UI / LOD selector / popup         │
│  google_maps.py ── dual-engine / import / Collection│
│  __init__.py ── registration / bl_info             │
├──────────────────────────────────────────────────┤
│           Subprocess Parsing Layer                  │
│  google_maps_rd.py ── DrawCall scan / LOD dedup    │
│  meshdata.py ── vertex/index/UV extraction         │
│  rdutils.py ── RenderDoc capture wrapper           │
├──────────────────────────────────────────────────┤
│            API Compatibility Layer (9 items)        │
│  GetDrawcalls ↔ GetRootActions                     │
│  GetConstantBuffer ↔ GetConstantBlock              │
│  bindPoint ↔ cbn index                             │
│  resourceId ↔ descriptor.resource                  │
│  Pipeline null → raw buffer fallback               │
│  Column-major matrix → auto transpose              │
│  DrawFlags ↔ ActionFlags                           │
│  GetTexture ↔ GetTextures iteration                │
│  GetBindpointMapping ↔ descriptor API              │
├──────────────────────────────────────────────────┤
│              Dual-Engine Runtime                    │
│  Engine A: Python 3.11 + renderdoc.pyd v1.43       │
│  Engine B: Python 3.9  + renderdoc.pyd v1.14       │
└──────────────────────────────────────────────────┘
```

---

## Design Philosophy

### 1. Automatic Dual-Engine Switching

- **Engine B** (Py3.9 + pyd v1.14): Tried first, exact match for RD 1.13~1.14
- **Engine A** (Py3.11 + pyd v1.43): Auto-fallback, supports RD 1.15~1.43
- Fully transparent to the user, no version selection needed

### 2. Smart LOD Filtering

Google Earth uses a quadtree tile system with multiple LOD levels in the same viewport (data below for technical research reference only):

| LOD | tile_size | Coverage | Detail |
|-----|-----------|----------|--------|
| LOD0 | 8.83e-09 | Smallest | Finest |
| LOD1 | 1.77e-08 | 4x | Medium |
| LOD2 | 3.53e-08 | 16x | Coarse |

**Filtering Modes**:
- `Best Quality`: Keep only the finest tile per position (exact coordinate dedup)
- `LOD0/1/2`: Specified level, missing areas auto-filled from adjacent levels (no gaps)
- `All LODs`: Import everything, grouped by Collection for manual management

### 3. Automatic Collection Grouping

All imported tiles are automatically sorted into Blender Collections by LOD level:

```
Scene Collection
  ├── LOD0_Finest      ← Finest detail (keep)
  ├── LOD1_Medium      ← Medium (optionally hide)
  ├── LOD2_Coarse      ← Coarse (hide to remove large tile overlap)
  └── LOD3_VeryCoarse  ← Coarsest (usually deletable)
```

> Toggle the 👁 eye icon next to a Collection in the Outliner to show/hide an entire LOD level.

---

## Installation

### Download

Pre-built plugin package is available in [Releases](../../releases):

- **`MapsModelsImporter_Enhanced_v0.5.0.zip`** (~37 MB) — Ready to install, includes all bundled Python runtimes and RenderDoc libraries

### Method 1: ZIP Install (Recommended)

1. Download `MapsModelsImporter_Enhanced_v0.5.0.zip` from [Releases](../../releases)
2. Blender → `Edit` → `Preferences` → `Add-ons` → `Install` → Select the ZIP
3. Search "Maps Models" → Enable (by enabling, you acknowledge that you have read and agreed to the disclaimer and risk warnings in this README)

### Method 2: Manual Copy

Copy `MapsModelsImporter/` to:
```
Windows: %APPDATA%\Blender Foundation\Blender\5.1\scripts\addons\
```

---

## Usage (For Local Technical Research Only)

### Step 1: Capture (Local Technical Testing)

1. Double-click `Chrome_GPU/Chrome_GPU_Debug_Launcher.bat`
2. Select **[1] Universal**
3. Follow terminal prompts (inject → OK → capture)
4. Save `.rdc` file (**local storage only, never share publicly**)

### Step 2: Import into Blender (Local Technical Research)

1. `File` → `Import` → `Google Maps Capture (.rdc)`
2. Select `.rdc` file (locally captured files only)
3. Configure import options in the right panel
4. Click Import → wait for completion popup

### Import Settings

| Setting | Description |
|---------|-------------|
| **LOD Mode** | Select detail level. `Best Quality` (default) auto-dedup keeping finest. `LOD0/1/2` selects specific level with auto-fill for missing areas |
| **Min Texture** | Filter small texture tiles (`No Filter` / `256px+` / `512px+`) |
| **Max Blocks** | Limit max imported tiles (`-1` = unlimited) |

---

## Compatibility

| Component | Supported Range |
|-----------|----------------|
| **RenderDoc** | 1.13, 1.15, 1.20, 1.23, 1.24, 1.25, 1.26, 1.27, 1.30, 1.31, 1.32, 1.43 (12 versions tested) |
| **Blender** | 4.0, 4.1, 4.2, 5.0, 5.1+ |
| **OS** | Windows 10/11 64-bit |
| **Data Source** | Google Earth Web, Google Maps 3D (for local technical research only) |

---

## Building renderdoc.pyd

To support newer RenderDoc versions (e.g., v1.44+), compile from source (for technical research only, under RenderDoc MIT License):

### Requirements
- Visual Studio 2022 (Community or above)
- Python 3.11 (full install with dev headers + libs)
- Git

### Build Steps

```bash
# 1. Clone RenderDoc source (MIT License)
git clone --depth 1 --branch v1.43 https://github.com/baldurk/renderdoc.git

# 2. Set Python path
set RENDERDOC_PYTHON_PREFIX64=D:\Python311

# 3. Initialize VS environment and build
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat"
msbuild renderdoc.sln /p:Configuration=Release /p:Platform=x64 /p:PlatformToolset=v143 /m

# 4. Output files
# renderdoc.dll → x64\Release\renderdoc.dll
# renderdoc.pyd → x64\Release\pymodules\renderdoc.pyd
```

Place the output `renderdoc.dll` and `renderdoc.pyd` into the plugin's `bin/win64/python311/` directory (for local technical research only).

---

## File Structure

```
MapsModelsImporter/
├── __init__.py              # Add-on registration + bl_info
├── operators.py             # Import operator + UI + popup
├── google_maps.py           # Dual-engine dispatch + Blender import + Collection
├── google_maps_rd.py        # .rdc parsing + LOD filtering + API compat layer
├── meshdata.py              # Vertex/index/UV data extraction
├── rdutils.py               # RenderDoc capture wrapper
├── preferences.py           # Add-on preferences
├── properties.py            # Scene properties
├── panels.py                # UI panels
├── utils.py                 # Utility functions
└── bin/win64/
    ├── python311/           # Engine A runtime
    │   ├── python.exe       # Python 3.11 embedded
    │   ├── renderdoc.pyd    # v1.43 (self-compiled)
    │   └── renderdoc.dll    # v1.43 (self-compiled)
    └── python39/            # Engine B runtime
        ├── python.exe       # Python 3.9 embedded
        ├── renderdoc.pyd    # v1.14 (prebuilt)
        └── renderdoc.dll    # v1.14

Chrome_GPU/
└── Chrome_GPU_Debug_Launcher.bat  # Chrome capture script (local technical testing only)
```

---

## Contributors & Credits

### Original Project

- **[Élie Michel](https://github.com/eliemichel)** — Original author of MapsModelsImporter, created the core algorithm for extracting Google Maps/Earth 3D data from RenderDoc captures
- **Original Repository**: [eliemichel/MapsModelsImporter](https://github.com/eliemichel/MapsModelsImporter)

### Dependencies

- **[Baldur Karlsson](https://github.com/baldurk)** — Author of [RenderDoc](https://github.com/baldurk/renderdoc), providing core GPU frame capture and replay capabilities (MIT License)
- **[Blender Foundation](https://www.blender.org/)** — Blender open-source 3D creation suite (GPLv2+)

### Enhanced Version

- Dual-engine architecture, RenderDoc 1.13~1.43 full-version API compatibility layer
- renderdoc.pyd v1.43 self-compiled (VS2022 + Python 3.11)
- Smart LOD filtering + missing area auto-fill + exact position deduplication
- LOD Collection auto-grouping
- Oversized texture auto-downscaling, import completion popup
- Chrome GPU capture universal script (all versions tested, for local technical testing only)

---

## License

This project is licensed under **GPLv3**. By using this project, you acknowledge that you have read and agreed to the license terms below and the disclaimer and risk warnings in this README.

| Component | License | Copyright |
|-----------|---------|-----------|
| MapsModelsImporter Core | MIT | © 2019-2022 Élie Michel |
| RenderDoc Libraries | MIT | © 2015-2019 Baldur Karlsson |
| Enhanced Additions | MIT | © 2026 |

See [LICENSE](LICENSE) and [Licenses.txt](Licenses.txt) for details.

---

## Changelog

### v0.5.0 (2026-04-10) — Enhanced Edition
- ✅ RenderDoc 1.13 ~ 1.43 full version support (12 versions tested)
- ✅ Blender 4.0 ~ 5.1+ compatible
- ✅ Dual-engine architecture (Engine A: Py3.11+v1.43, Engine B: Py3.9+v1.14)
- ✅ 9 RenderDoc API compatibility adaptations (auto-detect)
- ✅ renderdoc.pyd v1.43 self-compiled (VS2022 + Python 3.11)
- ✅ Raw buffer fallback parsing (fix ANGLE Pipeline=null)
- ✅ Column-major matrix auto-transpose
- ✅ LOD tiered filtering (LOD0/1/2 + Best Quality)
- ✅ Missing area auto-fill from adjacent LOD
- ✅ Exact position deduplication (safe, no false building deletion)
- ✅ LOD Collection auto-grouping (one-click hide large tiles)
- ✅ Oversized texture auto-downscaling (>2048×2048)
- ✅ Import complete/fail popup + wait cursor
- ✅ Chrome GPU capture universal script (Universal + Legacy dual mode, local technical testing only)
- ✅ Import speed 15x faster (~446s → ~30s)

### v0.4.1 — Original
- Original MapsModelsImporter by Élie Michel
- Supports RenderDoc 1.13, Blender 2.83~3.x
