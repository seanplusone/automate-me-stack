# Non-npm preset

`presets/make-app/` is a synthetic preset for a project with no `package.json`. Its manifest is `tasks.json`, its scripts live under `targets`, its dependencies under `requires`, and it skips `.venv`. `check/test_non_npm_preset.py` runs `scaffold.py` and `check_kickoff.py` on it with `--presets-dir`.
