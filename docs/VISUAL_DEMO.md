# Visual Demo

The visual demo is a self-contained animated HTML artifact generated from one kernel run.

It does **not** connect to external systems and performs no real-world side effects.

## Repo-local command

```bash
PATH="$PWD/bin:$PATH" hermes-cli \
  --persistence-summary \
  --visual-demo \
  --demo-mode advanced \
  --demo-duration 60
```

The JSON output includes:

```json
{
  "visual_demo": {
    "status": "created",
    "mode": "advanced",
    "duration_seconds": 60,
    "path": ".runtime/visuals/hermes-visual-demo-...-advanced.html",
    "open_hint": "open ..."
  }
}
```

Open the generated HTML path in a browser to view the real-time canvas animation.

## Make target

```bash
make visual-demo
```

## Perception request flags

The CLI accepts the following flags so operators can request future perception capability reviews without crashing the demo command:

```bash
--visual-recognition
--facial-recognition
--eye-tracking
--emotional-tracking
```

Current behavior is deliberately bounded:

- no camera capture starts
- no microphone capture starts
- no facial identity recognition runs
- no gaze tracking runs
- no emotion inference is claimed as truth
- approval requests are created for future adapter review

## Configuration

Default values come from `pyproject.toml` under:

```toml
[tool.hermes-cognitive-kernel]
```

Optional config file:

```bash
PATH="$PWD/bin:$PATH" hermes-cli --config kernel.example.yaml --visual-demo
```

Environment overrides:

```bash
HCK_DEMO_MODE=advanced \
HCK_DEMO_DURATION=60 \
HCK_VISUAL_DEMO_DIR=.runtime/visuals \
PATH="$PWD/bin:$PATH" hermes-cli --visual-demo
```
