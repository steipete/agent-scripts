---
name: openai-image-gen
description: "OpenAI Images API: batches, prompt sampler, gallery."
---

# OpenAI Image Gen

Generate PNGs and an HTML gallery with the OpenAI Images API. Repeat `--prompt` for one image per prompt. Without explicit prompts, `--count` selects the number of random prompts.

## Setup

Set `OPENAI_API_KEY` for generation. Preview prompts with `--dry-run` without a key, network access, or output files.

## Run

From any directory (outputs to `~/Projects/tmp/...` when present; else `./tmp/...`):

```bash
python3 ~/Projects/agent-scripts/skills/openai-image-gen/scripts/gen.py
open ~/Projects/tmp/openai-image-gen-*/index.html
```

Useful flags:

```bash
python3 ~/Projects/agent-scripts/skills/openai-image-gen/scripts/gen.py --count 16 --model gpt-image-1.5
python3 ~/Projects/agent-scripts/skills/openai-image-gen/scripts/gen.py --dry-run --prompt "A lobster astronaut" --prompt "A lobster pilot"
python3 ~/Projects/agent-scripts/skills/openai-image-gen/scripts/gen.py --size 1536x1024 --quality high --out-dir ./out/images
```

## Output

- `*.png` images
- `prompts.json` (prompt ↔ file mapping)
- `index.html` (thumbnail gallery)
