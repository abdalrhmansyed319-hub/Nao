# fish/ — Fish Audio helper (runs inside GitHub Actions)

This sandbox cannot reach `api.fish.audio` (egress allowlist = GitHub / npm / PyPI only),
so `.github/workflows/fish-vo.yml` runs `run.py` on a GitHub runner and commits the results back.

## One-time setup
1. https://github.com/abdalrhmansyed319-hub/Nao/settings/secrets/actions
2. **New repository secret** → Name: `FISH_API_KEY` → Value: your `sk-fish-...` key
   (the key is read from `secrets.FISH_API_KEY` inside the workflow; it is never written to the repo)

## How to trigger
- **Search the voice library**: push `seven_over_seven/fish/cmd/<anything>.json`:
  `{"cmd": "search", "lang": "ar", "query": "عربي", "page_size": 30}` → results in `logs/search_ar.txt`
- **Audition**: push `{"cmd": "audition", "plan": "plan.json"}` → mp3 files in `out/`
- **TTS one line**: `{"cmd": "tts", "voice": "<id>", "text": "...", "label": "name", "model": "s3-pro-free"}`
- **Probe**: `{"cmd": "probe"}`

Workflow runs on push to `cmd/*.json`, processes the newest file, moves it to `logs/cmd_done/`,
and commits `out/` + `logs/` back to the branch.
