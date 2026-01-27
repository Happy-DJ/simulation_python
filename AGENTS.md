# Project Knowledge Base

Discrete event simulation platform: FastAPI backend, Python simulation core, Vue 3 + TypeScript frontend.

## Quick Reference

| Task | Location | Notes |
|------|----------|-------|
| Backend API routes | `backend/app/api/` | scenario.py, simulation.py, image_source.py, component.py |
| Database models | `backend/app/database/sqlite.py` | SQLAlchemy async models |
| Pydantic schemas | `backend/app/models/schemas.py` | API I/O validation |
| Simulation engine | `packages/simulation-core/simulation_core/engine/` | SimulationEngine, EventQueue, TimeManager |
| Components | `packages/simulation-core/simulation_core/components/` | BaseComponent and implementations |
| Frontend views | `frontend/src/views/` | ImageSourceView, ScenarioView, SimulationView |
| Frontend stores | `frontend/src/stores/` | Pinia stores for API state |
| Frontend API | `frontend/src/api/index.ts` | Axios wrapper |

## Build / Lint / Test Commands

### Backend (run from project root)

```bash
# Install dependencies
pip install -r requirements.txt

# Run API server (port 8000)
uvicorn backend.app.main:app --reload

# No linter/test configured
```

### Frontend (run from frontend/)

```bash
# Install dependencies
npm install  # or pnpm install

# Dev server (port 3000)
npm run dev

# Production build
npm run build

# Preview build
npm run preview

# No linter/test configured
```

### Simulation Core (standalone)

```bash
cd data/workspaces/{scenario_id}
pip install -r requirements.txt
python main.py
```

## Code Style Guide

### Python (Backend + Simulation Core)

**Imports**: stdlib -> third-party -> local. Use absolute imports.

```python
import json
import asyncio
from pathlib import Path
from typing import Dict, Any, List, Optional

from fastapi import APIRouter, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..database.sqlite import get_db, ScenarioModel
from ..models.schemas import ScenarioCreate
```

**Naming**:
- Functions/variables: `snake_case`
- Classes: `PascalCase`
- Constants: `UPPER_SNAKE`
- Private: `_leading_underscore`

**Types**: Use Pydantic for API schemas, `typing` for internal functions.

**Paths**: Always use `pathlib.Path`, not string concatenation.

**Async**: Use `async/await` for DB and I/O operations.

**Errors**: Raise `HTTPException` with clear detail messages.

```python
if not scenario:
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Scenario '{scenario_id}' not found"
    )
```

**JSON I/O**: UTF-8 encoding, `ensure_ascii=False` for Chinese.

```python
json.dumps(data, ensure_ascii=False, indent=2)
Path("file.json").write_text(content, encoding="utf-8")
```

### Simulation Core Specifics

- Engine uses async run loop; call with `asyncio.run(engine.run())`
- Components extend `BaseComponent`, implement lifecycle hooks: `on_init`, `on_start`, `on_update`, `on_end`, `on_destroy`
- Create components via registry in `components/__init__.py`
- Entities must call `on_destroy` and write timeline if `result_writer` exists
- No import-time side effects; prefer explicit initialization

### Frontend (Vue 3 + TypeScript)

**Component structure**:
```vue
<template>...</template>
<script setup lang="ts">...</script>
<style scoped lang="scss">...</style>
```

**State**: Use Pinia stores in `frontend/src/stores/`.

**Types**: Shared types in `frontend/src/types/index.ts`.

**API calls**: Use `frontend/src/api/index.ts`, never raw axios in views.

```typescript
import api from "@/api"
const res = await api.get("/api/scenarios")
```

**Naming**:
- Components: `PascalCase.vue`
- Variables/functions: `camelCase`
- Types/interfaces: `PascalCase`

**Error handling**: Show Element Plus messages for user-facing errors.

**Styles**: Prefer scoped SCSS or `assets/styles/`. Avoid inline styles except trivial layout.

**TypeScript**: Strict mode enabled. No `any`, no `@ts-ignore`.

## Project Conventions

- Scenario workspaces cloned to `data/workspaces/{scenario_id}/`
- Simulation core template at `packages/simulation-core/simulation_core/`
- Package API builds ZIP from workspace for download
- Config files use `indent=2` pretty-print

## Known Gaps

- No linter/formatter configured (frontend or backend)
- No test framework configured
- Root README is misspelled as `REAMDE.md`
- `basedpyright` LSP not installed; `lsp_diagnostics` will fail

## Directory Structure

```
./
├── backend/                 # FastAPI app
│   └── app/
│       ├── api/             # Route handlers
│       ├── database/        # SQLAlchemy models
│       ├── models/          # Pydantic schemas
│       ├── services/        # Business logic
│       └── config.py        # Settings
├── frontend/                # Vue 3 SPA
│   └── src/
│       ├── api/             # Axios client
│       ├── components/      # Reusable components
│       ├── stores/          # Pinia stores
│       ├── types/           # TypeScript types
│       └── views/           # Page components
├── packages/simulation-core/ # Simulation engine template
│   └── simulation_core/
│       ├── engine/          # SimulationEngine, EventQueue
│       ├── components/      # BaseComponent, implementations
│       ├── entities/        # Entity classes
│       └── utils/           # ResultWriter, logger
├── data/                    # Runtime data
│   ├── workspaces/          # Per-scenario cloned projects
│   ├── uploads/             # Uploaded files
│   └── results/             # Simulation outputs
└── config/                  # Component config JSON
```
