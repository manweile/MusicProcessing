# CI/CD Workflow Refactoring Plan

## Overview

This document outlines a proposed refactoring of the GitHub Actions CI/CD workflows to separate concerns between GitHub Remote CI and GitHub Local Actions (GLA) execution paths.

**Reference:** `.github/workflows/python-app.yml` (current monolithic approach)

---

## Problem Statement

The current `python-app.yml` workflow mixes two distinct execution contexts:

1. **GitHub Remote CI** (cloud runners)
   - Requires caching strategies (FFmpeg, pip, wxPython wheel)
   - Needs artifact uploads for diagnostics
   - Uses GitHub Actions features (checkout, cache actions)

2. **GitHub Local Actions** (local `act` runner)
   - Already has Docker volume mounts for caching
   - Already has mounted workspace (no checkout needed)
   - Requires special environment setup (`/dev/shm` paths)
   - Needs `ACT` environment detection

**Current Impact:**

- Multiple `if: steps.detect-act...` conditionals scattered throughout
- 10+ branches handling different logic paths
- Cognitive complexity for maintenance and debugging
- Difficult to optimize for either context independently
- Testing requires validating both paths simultaneously

---

## Proposed Solution

### Strategy: Single GLA Guard Dispatcher

Create a lightweight guard workflow that detects the execution environment and dispatches to the appropriate specialized workflow.

```text
ci-pipeline.yml (orchestrator)
        ↓
unit-tests-gla-guard.yml (detector & router)
        ├── [if remote] → unit-tests-ci.yml (GitHub Remote CI)
        └── [if local]  → unit-tests-gla.yml (GitHub Local Actions)
```

---

## Detailed Design

### 1. New Guard Workflow: `.github/workflows/unit-tests-gla-guard.yml`

**Purpose:** Detect execution context and route to appropriate workflow

```yaml
# @file unit-tests-gla-guard.yml
# @author Gerald Manweiler
#
# @brief GitHub Actions guard workflow that routes to appropriate test pipeline.
#
# @details Detects whether running in GitHub Remote CI or GitHub Local Actions environment.
# Routes to dedicated workflow optimized for the detected environment.
#
# @version 1.0.0
# @date 2026-11-29
#
# @copyright Copyright (c) 2026 Gerald Manweiler

name: Unit Tests (GLA Guard)

on:
  workflow_call:

jobs:
  detect-runner-and-dispatch:
    name: Route to appropriate test workflow
    runs-on: ubuntu-latest
    permissions:
      contents: read
    steps:
      - name: Detect if running in act
        id: detect-act
        run: echo "is-act=${ACT:-false}" >> "$GITHUB_OUTPUT"

      - name: Checkout Repository
        uses: actions/checkout@v4

      - name: Call GitHub Remote CI workflow
        if: steps.detect-act.outputs.is-act == 'false'
        uses: ./.github/workflows/unit-tests-ci.yml

      - name: Call GitHub Local Actions workflow
        if: steps.detect-act.outputs.is-act == 'true'
        uses: ./.github/workflows/unit-tests-gla.yml
```

**Benefits:**

- Single point of detection
- Minimal overhead
- Clear routing logic

---

### 2. Specialized CI Workflow: `.github/workflows/unit-tests-ci.yml`

**Purpose:** Optimized for GitHub Remote CI runners

**Key Characteristics:**

- ✅ Cloud-based caching for FFmpeg, pip, wxPython wheel
- ✅ Artifact uploads for diagnosis
- ✅ Explicit checkout step
- ✅ Cache hit/miss handling
- ✅ Zero `act`-specific logic
- ✅ Cleaner, more maintainable code

**Structure (outline):**

```yaml
# @file unit-tests-ci.yml
# @author Gerald Manweiler
#
# @brief GitHub Actions workflow for remote CI execution.
#
# @details Sets up Python environment with caching strategies optimized
# for GitHub Remote CI runners. Installs FFmpeg, system dependencies,
# Python packages, and runs complete unit test suite.
#
# @version 1.0.0
# @date 2026-11-29
#
# @copyright Copyright (c) 2026 Gerald Manweiler

name: Unit Tests (CI)

on:
  workflow_call:

env:
  FFMPEG_HOST: "github.com"
  FFMPEG_REPO: "BtbN/FFmpeg-Builds"
  FFMPEG_RELEASE_TAG: "latest"
  FFMPEG_ARCHIVE: "ffmpeg-n8.1-latest-linux64-gpl-8.1.tar.xz"
  WX_PYTHON_WHEEL_FILE: "wxpython-4.3.2+ubuntu2604-cp314-cp314-linux_x86_64.whl"
  WX_PYTHON_WHEEL_URL: "https://github.com/wxWidgets/Phoenix/releases/download/wxPython-4.3.2/wxpython-4.3.2+ubuntu2604-cp314-cp314-linux_x86_64.whl"

jobs:
  run-unit-tests:
    name: Unit Tests
    runs-on: ubuntu-26.04
    permissions:
      contents: read
      actions: write
    steps:
      - name: Checkout Repository
        uses: actions/checkout@v4
        with:
          repository: ${{ github.repository }}
          ref: ${{ github.sha }}
          fetch-depth: 1
          submodules: false

      - name: Set up Python 3.14
        uses: actions/setup-python@v5
        with:
          python-version: "3.14"

      # Cache operations - always run, no conditionals
      - name: Cache FFmpeg Download
        uses: actions/cache@v4
        id: cache-ffmpeg
        with:
          path: .cache/ffmpeg/${{ env.FFMPEG_ARCHIVE }}
          key: ${{ runner.os }}-ffmpeg-${{ env.FFMPEG_RELEASE_TAG }}

      - name: Download FFmpeg
        if: steps.cache-ffmpeg.outputs.cache-hit != 'true'
        run: |
          # Simplified logic: download if cache miss
          FFMPEG_URL="https://${FFMPEG_HOST}/${FFMPEG_REPO}/releases/download/${FFMPEG_RELEASE_TAG}/${FFMPEG_ARCHIVE}"
          mkdir -p .cache/ffmpeg
          if ! curl -fsSL --retry 5 --retry-delay 2 "${FFMPEG_URL}" -o ".cache/ffmpeg/${FFMPEG_ARCHIVE}" || \
             ! xz -t ".cache/ffmpeg/${FFMPEG_ARCHIVE}"; then
            rm -f ".cache/ffmpeg/${FFMPEG_ARCHIVE}"
            echo "Error: Failed to download FFmpeg"
            exit 1
          fi

      - name: Extract and Install FFmpeg
        run: |
          # Straightforward installation - no act logic
          sudo mkdir -p /opt/ffmpeg/extracted
          sudo tar --strip-components 1 -xf ".cache/ffmpeg/${FFMPEG_ARCHIVE}" -C /opt/ffmpeg/extracted
          sudo install -m 755 /opt/ffmpeg/extracted/bin/ffmpeg /usr/local/bin/ffmpeg
          sudo install -m 755 /opt/ffmpeg/extracted/bin/ffprobe /usr/local/bin/ffprobe
          ffmpeg -version
          ffprobe -version

      - name: Install wxPython system dependencies
        run: |
          sudo apt-get update
          sudo apt-get install -y --no-install-recommends \
            libgtk-3-dev \
            libglib2.0-dev \
            libnotify-dev \
            libsm-dev \
            libsdl2-2.0-0 \
            libcurl4-openssl-dev \
            freeglut3-dev \
            pkg-config \
            xvfb \
            xauth

      - name: Cache pip modules
        uses: actions/cache@v4
        with:
          path: ~/.cache/pip
          key: ${{ runner.os }}-python-${{ hashFiles('**/requirements.txt') }}
          restore-keys: |
            ${{ runner.os }}-python-

      - name: Cache wxPython wheel
        id: cache-wxpython
        uses: actions/cache@v4
        with:
          path: .cache/wxpython/${{ env.WX_PYTHON_WHEEL_FILE }}
          key: ${{ runner.os }}-${{ runner.arch }}-wxpython-${{ env.WX_PYTHON_WHEEL_FILE }}

      - name: Download wxPython
        if: steps.cache-wxpython.outputs.cache-hit != 'true'
        run: |
          mkdir -p .cache/wxpython
          if ! curl -fsSL --retry 5 --retry-delay 2 "$WX_PYTHON_WHEEL_URL" \
               -o ".cache/wxpython/$WX_PYTHON_WHEEL_FILE" || \
             ! python -m zipfile -t ".cache/wxpython/$WX_PYTHON_WHEEL_FILE" >/dev/null; then
            echo "Error: Failed to download wxPython wheel"
            exit 1
          fi

      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install ".cache/wxpython/$WX_PYTHON_WHEEL_FILE"
          pip install -r requirements.txt

      - name: Test model and unit suites
        env:
          PYTHONTRACEMALLOC: 1
        run: |
          for pattern in \
            'test_cli_*.py' \
            'test_controllers_*.py' \
            'test_core_*.py' \
            'test_models_*.py' \
            'test_project_main.py' \
            'test_support_*.py'
          do
            xvfb-run -a python -m unittest discover -v -s tests -p "$pattern"
          done

      - name: Test GUI functional suite
        env:
          PYTHONTRACEMALLOC: 1
        run: |
          for pattern in 'test_gui_*.py'; do
            xvfb-run -a python -m unittest discover -v -s tests -p "$pattern"
          done
```

**Key Differences from Current:**

- No `detect-act` step (not needed)
- No conditional cache steps (always cache for remote CI)
- No `GLA_GENERATED_PATH` setup (not applicable)
- Simpler download logic (no act-specific checks)
- `PYTHONTRACEMALLOC=1` always enabled (trace memory in cloud)

---

### 3. Specialized GLA Workflow: `.github/workflows/unit-tests-gla.yml`

**Purpose:** Optimized for GitHub Local Actions development

**Key Characteristics:**

- ✅ Skips caching (Docker volumes handle this)
- ✅ Skips checkout (workspace already mounted)
- ✅ Faster startup (no I/O overhead)
- ✅ GLA-specific environment setup
- ✅ Zero GitHub Remote CI logic
- ✅ Optimized for developer experience

**Structure (outline):**

```yaml
# @file unit-tests-gla.yml
# @author Gerald Manweiler
#
# @brief GitHub Local Actions optimized workflow for local testing.
#
# @details Runs unit test suite optimized for GitHub Local Actions environment.
# Skips checkout and caching (handled by Docker volume mounts).
# Sets up shared memory paths for test isolation.
#
# @version 1.0.0
# @date 2026-11-29
#
# @copyright Copyright (c) 2026 Gerald Manweiler

name: Unit Tests (GLA)

on:
  workflow_call:

env:
  FFMPEG_HOST: "github.com"
  FFMPEG_REPO: "BtbN/FFmpeg-Builds"
  FFMPEG_RELEASE_TAG: "latest"
  FFMPEG_ARCHIVE: "ffmpeg-n8.1-latest-linux64-gpl-8.1.tar.xz"
  WX_PYTHON_WHEEL_FILE: "wxpython-4.3.2+ubuntu2604-cp314-cp314-linux_x86_64.whl"
  WX_PYTHON_WHEEL_URL: "https://github.com/wxWidgets/Phoenix/releases/download/wxPython-4.3.2/wxpython-4.3.2+ubuntu2604-cp314-cp314-linux_x86_64.whl"

jobs:
  run-unit-tests:
    name: Unit Tests (Local)
    runs-on: ubuntu-26.04
    permissions:
      contents: read
    steps:
      # NO checkout step - workspace already mounted via Docker volume

      - name: Set up Python 3.14
        uses: actions/setup-python@v5
        with:
          python-version: "3.14"

      # NO caching steps - Docker volumes persist between runs

      - name: Extract and Install FFmpeg
        run: |
          # Check if already installed, skip if valid
          if [ -f /opt/ffmpeg/.installed-archive ] && \
             [ "$(cat /opt/ffmpeg/.installed-archive)" = "${FFMPEG_RELEASE_TAG}/${FFMPEG_ARCHIVE}" ] && \
             command -v ffmpeg >/dev/null 2>&1; then
            echo "FFmpeg ${FFMPEG_RELEASE_TAG}/${FFMPEG_ARCHIVE} already installed"
            exit 0
          fi

          if [ ! -f ".cache/ffmpeg/${FFMPEG_ARCHIVE}" ]; then
            echo "FFmpeg archive not found in cached volume"
            exit 1
          fi

          echo "Extracting ${FFMPEG_ARCHIVE}"
          sudo mkdir -p /opt/ffmpeg/extracted
          sudo tar --strip-components 1 -xf ".cache/ffmpeg/${FFMPEG_ARCHIVE}" -C /opt/ffmpeg/extracted
          sudo install -m 755 /opt/ffmpeg/extracted/bin/ffmpeg /usr/local/bin/ffmpeg
          sudo install -m 755 /opt/ffmpeg/extracted/bin/ffprobe /usr/local/bin/ffprobe
          echo "${FFMPEG_RELEASE_TAG}/${FFMPEG_ARCHIVE}" | sudo tee /opt/ffmpeg/.installed-archive >/dev/null
          ffmpeg -version
          ffprobe -version

      - name: Install wxPython system dependencies
        run: |
          if command -v xvfb-run >/dev/null 2>&1; then
            echo "System dependencies already installed"
            exit 0
          fi

          sudo apt-get update
          sudo apt-get install -y --no-install-recommends \
            libgtk-3-dev \
            libglib2.0-dev \
            libnotify-dev \
            libsm-dev \
            libsdl2-2.0-0 \
            libcurl4-openssl-dev \
            freeglut3-dev \
            pkg-config \
            xvfb \
            xauth

      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install ".cache/wxpython/$WX_PYTHON_WHEEL_FILE"
          pip install -r requirements.txt

      - name: Setup GLA shared memory paths
        run: |
          export GLA_GENERATED_PATH=/dev/shm/generated_files
          rm -rf "$GLA_GENERATED_PATH"
          mkdir -p "$GLA_GENERATED_PATH"

      - name: Test model and unit suites
        env:
          GLA_GENERATED_PATH: /dev/shm/generated_files
          PYTHONTRACEMALLOC: 0
        run: |
          for pattern in \
            'test_cli_*.py' \
            'test_controllers_*.py' \
            'test_core_*.py' \
            'test_models_*.py' \
            'test_project_main.py' \
            'test_support_*.py'
          do
            xvfb-run -a python -m unittest discover -v -s tests -p "$pattern"
          done

      - name: Test GUI functional suite
        env:
          GLA_GENERATED_PATH: /dev/shm/generated_files
          PYTHONTRACEMALLOC: 0
        run: |
          for pattern in 'test_gui_*.py'; do
            xvfb-run -a python -m unittest discover -v -s tests -p "$pattern"
          done
```

**Key Differences from Current:**

- No checkout (workspace mounted)
- No GitHub cache actions (volume mounts provide persistence)
- Always sets `GLA_GENERATED_PATH` (no detection needed)
- Simpler FFmpeg check (just verify installed, skip cache logic)
- `PYTHONTRACEMALLOC=0` (not needed locally)

---

### 4. Update CI Orchestrator: `.github/workflows/ci-pipeline.yml`

**Change:**

```yaml
# BEFORE
jobs:
  unit-tests:
    uses: ./.github/workflows/python-app.yml

# AFTER
jobs:
  unit-tests:
    uses: ./.github/workflows/unit-tests-gla-guard.yml
```

---

## Comparison: Before vs After

| Aspect | Current | Proposed |
| -------- | --------- | ---------- |
| **Number of workflows** | 1 (python-app.yml) | 4 (guard + 2 specialized + ci-pipeline) |
| **Conditional branches** | 10+ `if: steps.detect-act...` | 1 (in guard only) |
| **Logic complexity per file** | High (mixed concerns) | Low (focused purpose) |
| **Maintainability** | Difficult (understand both paths) | Easy (optimize one path) |
| **Performance (Remote)** | Overhead from unused act logic | Fully optimized for GitHub |
| **Performance (Local)** | Waits for cache checks | Runs immediately |
| **Testing** | Both paths in one test suite | Test paths independently |
| **Onboarding** | "Here's why this is complicated..." | "Local uses local workflow" |
| **FFmpeg logic** | ~40 lines with conditionals | ~15 lines (CI), ~15 lines (GLA) |

---

## Implementation Roadmap

### Phase 1: Create New Workflows (Non-Breaking)

1. Create `unit-tests-ci.yml` from `python-app.yml` (remove all act logic)
2. Create `unit-tests-gla.yml` from `python-app.yml` (remove all caching/checkout)
3. Create `unit-tests-gla-guard.yml` as dispatcher
4. **Keep `python-app.yml` unchanged** (fallback)

### Phase 2: Test and Validate

1. Update `ci-pipeline.yml` to call guard workflow
2. Run CI pipeline on feature branch
3. Run GLA tests locally with `.actrc`
4. Verify both paths work correctly
5. Monitor for issues in production

### Phase 3: Deprecate Old Workflow

1. After 1-2 weeks of stable operation, deprecate `python-app.yml`
2. Add comment referencing new workflows
3. Eventually remove (no longer needed)

---

## Benefits Summary

### For Remote CI (GitHub Runners)

- ✅ Faster startup (no act-specific checks)
- ✅ Clearer cache logic (always cache)
- ✅ Better performance (optimized path)
- ✅ Easier to debug (simple, focused code)

### For Local Actions (Developer Experience)

- ✅ Faster execution (skip checkout, caching)
- ✅ Clearer environment setup (always use `/dev/shm`)
- ✅ Better isolation (dedicated test paths)
- ✅ Easier to understand (specialized workflow)

### For Maintenance

- ✅ Single responsibility principle (each workflow does one thing)
- ✅ Reduced cognitive load (no mixed concerns)
- ✅ Easier to review changes (affects one path only)
- ✅ Independent testing (test each path separately)
- ✅ Flexible evolution (update CI/GLA independently)

---

## Risk Mitigation

| Risk | Mitigation |
|------|-----------|
| **Regression in remote CI** | Keep old workflow as fallback; test on feature branch first |
| **Regression in GLA experience** | Test locally before merging; monitor GLA logs |
| **Added maintenance burden** | 3 workflows instead of 1, but each simpler → net reduction |
| **Deployment complexity** | Phase 2 validation catches issues before production |

---

## Related Documentation

- [Environment.md](../Environment.md) — GLA setup instructions
- [.actrc](./.actrc) — Local Actions configuration
- [python-app.yml](.github/workflows/python-app.yml) — Current monolithic workflow

---

**Author:** Gerald Manweiler
**Date:** 2026-11-29
**Status:** Planning (not yet implemented)
