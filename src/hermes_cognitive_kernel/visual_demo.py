"""Self-contained visual demos for the Hermes Cognitive Kernel."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

from .models import to_jsonable, utc_now_iso


class VisualDemoRenderer:
    """Render a browser-based animated HTML visualization from a kernel run."""

    def __init__(self, output_dir: str | Path = ".runtime/visuals") -> None:
        self.output_dir = Path(output_dir).expanduser().resolve()
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def render(
        self,
        result: dict[str, Any],
        *,
        mode: str = "standard",
        duration_seconds: int = 30,
    ) -> dict[str, Any]:
        safe_mode = mode if mode in {"standard", "advanced"} else "standard"
        safe_duration = max(1, int(duration_seconds))
        run_id = str(result.get("run_id", "demo"))[:8]
        path = self.output_dir / f"hermes-visual-demo-{run_id}-{safe_mode}.html"
        payload = self._payload(result, safe_mode, safe_duration)
        path.write_text(self._html(payload), encoding="utf-8")
        return {
            "status": "created",
            "mode": safe_mode,
            "duration_seconds": safe_duration,
            "path": str(path),
            "open_hint": f"open {path}",
        }

    def _payload(self, result: dict[str, Any], mode: str, duration_seconds: int) -> dict[str, Any]:
        jsonable = to_jsonable(result)
        selected_goal = jsonable.get("selected_goal") or {}
        facts = jsonable.get("facts") or []
        goals = jsonable.get("goals") or []
        approvals = list(jsonable.get("approval_requests") or [])
        perception = jsonable.get("perception") or {}
        perception_approvals = list(perception.get("approval_requests") or [])
        approvals.extend(perception_approvals)
        perception_capabilities = list(perception.get("capabilities") or [])
        boundaries = jsonable.get("boundaries") or []
        return {
            "title": "Hermes Cognitive Kernel",
            "mode": mode,
            "durationSeconds": duration_seconds,
            "generatedAt": utc_now_iso(),
            "runId": jsonable.get("run_id"),
            "selectedGoal": selected_goal.get("name", "none"),
            "selectedDescription": selected_goal.get("description", "No selected goal."),
            "factCount": len(facts),
            "goalCount": len(goals),
            "approvalCount": len(approvals),
            "boundaryCount": len(boundaries),
            "goals": [goal.get("name", "goal") for goal in goals[:8]],
            "facts": [
                f"{fact.get('subject')} {fact.get('predicate')} {fact.get('object')}"
                for fact in facts[:10]
            ],
            "boundaries": [
                f"{boundary.get('feature')}: {boundary.get('status')}" for boundary in boundaries[:8]
            ],
            "perception": [
                f"{capability.get('feature')}: {capability.get('status')}"
                for capability in perception_capabilities[:8]
            ],
            "captureStarted": bool(perception.get("capture_started", False)),
        }

    def _html(self, payload: dict[str, Any]) -> str:
        payload_json = json.dumps(payload, sort_keys=True)
        escaped_title = html.escape(str(payload["title"]))
        return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{escaped_title} — Visual Demo</title>
  <style>
    :root {{
      color-scheme: dark;
      --bg: #03060b;
      --panel: rgba(9, 18, 32, 0.78);
      --blue: #16a3ff;
      --amber: #f5a623;
      --green: #70f0a0;
      --muted: #8ea4bc;
      --text: #eef7ff;
    }}
    html, body {{ margin: 0; width: 100%; height: 100%; background: var(--bg); color: var(--text); font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; overflow: hidden; }}
    canvas {{ position: fixed; inset: 0; width: 100vw; height: 100vh; }}
    .hud {{ position: fixed; left: 28px; top: 24px; width: min(520px, calc(100vw - 56px)); padding: 20px; border: 1px solid rgba(22,163,255,.35); border-radius: 22px; background: var(--panel); box-shadow: 0 20px 80px rgba(0,0,0,.42); backdrop-filter: blur(14px); }}
    .eyebrow {{ color: var(--amber); font-size: 12px; letter-spacing: .18em; text-transform: uppercase; font-weight: 800; }}
    h1 {{ margin: 8px 0 6px; font-size: clamp(28px, 4vw, 54px); line-height: .95; }}
    .goal {{ color: var(--blue); font-weight: 800; }}
    .desc {{ color: var(--muted); line-height: 1.45; }}
    .grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin-top: 18px; }}
    .stat {{ padding: 12px; border-radius: 14px; background: rgba(255,255,255,.055); border: 1px solid rgba(255,255,255,.08); }}
    .num {{ font-size: 28px; font-weight: 900; }}
    .label {{ font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: .08em; }}
    .rail {{ position: fixed; right: 28px; top: 24px; width: min(390px, calc(100vw - 56px)); max-height: calc(100vh - 48px); overflow: hidden; padding: 18px; border-radius: 22px; background: rgba(2, 6, 12, .56); border: 1px solid rgba(245,166,35,.24); }}
    .rail h2 {{ margin: 0 0 12px; font-size: 14px; color: var(--amber); text-transform: uppercase; letter-spacing: .12em; }}
    .line {{ margin: 8px 0; color: #cfe7ff; font-size: 13px; }}
    .footer {{ position: fixed; left: 28px; bottom: 22px; color: var(--muted); font-size: 12px; }}
  </style>
</head>
<body>
  <canvas id="field"></canvas>
  <section class="hud">
    <div class="eyebrow">Durable Runtime Visual Demo · <span id="mode"></span></div>
    <h1>Hermes Cognitive Kernel</h1>
    <div>Selected goal: <span class="goal" id="selectedGoal"></span></div>
    <p class="desc" id="description"></p>
    <div class="grid">
      <div class="stat"><div class="num" id="factCount"></div><div class="label">Facts</div></div>
      <div class="stat"><div class="num" id="goalCount"></div><div class="label">Goals</div></div>
      <div class="stat"><div class="num" id="approvalCount"></div><div class="label">Approvals</div></div>
      <div class="stat"><div class="num" id="boundaryCount"></div><div class="label">Boundaries</div></div>
    </div>
  </section>
  <aside class="rail">
    <h2>Live runtime stream</h2>
    <div id="stream"></div>
  </aside>
  <div class="footer">No external side effects. Visualizes one kernel run from persisted runtime state.</div>
  <script>
    const DATA = {payload_json};
    const $ = (id) => document.getElementById(id);
    $('mode').textContent = DATA.mode + ' · ' + DATA.durationSeconds + 's';
    $('selectedGoal').textContent = DATA.selectedGoal;
    $('description').textContent = DATA.selectedDescription;
    $('factCount').textContent = DATA.factCount;
    $('goalCount').textContent = DATA.goalCount;
    $('approvalCount').textContent = DATA.approvalCount;
    $('boundaryCount').textContent = DATA.boundaryCount;
    const stream = $('stream');
    [...DATA.goals.map(g => 'GOAL · ' + g), ...DATA.facts.map(f => 'FACT · ' + f), ...DATA.perception.map(p => 'PERCEPTION · ' + p), ...DATA.boundaries.map(b => 'BOUNDARY · ' + b)].forEach((line) => {{
      const div = document.createElement('div');
      div.className = 'line';
      div.textContent = line;
      stream.appendChild(div);
    }});

    const canvas = $('field');
    const ctx = canvas.getContext('2d');
    let width = 0, height = 0;
    function resize() {{
      width = canvas.width = Math.floor(innerWidth * devicePixelRatio);
      height = canvas.height = Math.floor(innerHeight * devicePixelRatio);
      canvas.style.width = innerWidth + 'px';
      canvas.style.height = innerHeight + 'px';
      ctx.setTransform(devicePixelRatio, 0, 0, devicePixelRatio, 0, 0);
    }}
    addEventListener('resize', resize); resize();

    const count = DATA.mode === 'advanced' ? 130 : 70;
    const nodes = Array.from({{length: count}}, (_, i) => ({{
      a: (i / count) * Math.PI * 2,
      r: 90 + (i % 17) * 13,
      s: 0.002 + (i % 11) * 0.00045,
      kind: i % 5,
    }}));
    const started = performance.now();
    function draw(now) {{
      const t = now - started;
      const progress = Math.min(1, t / (DATA.durationSeconds * 1000));
      ctx.clearRect(0, 0, innerWidth, innerHeight);
      const cx = innerWidth * 0.50;
      const cy = innerHeight * 0.54;
      const pulse = 1 + Math.sin(t * 0.003) * 0.04;
      const grd = ctx.createRadialGradient(cx, cy, 20, cx, cy, Math.max(innerWidth, innerHeight) * 0.7);
      grd.addColorStop(0, 'rgba(22,163,255,.22)');
      grd.addColorStop(.42, 'rgba(245,166,35,.08)');
      grd.addColorStop(1, 'rgba(3,6,11,0)');
      ctx.fillStyle = grd;
      ctx.fillRect(0, 0, innerWidth, innerHeight);
      for (const node of nodes) {{
        const angle = node.a + t * node.s;
        const radius = node.r * pulse + Math.sin(t * .002 + node.kind) * 34;
        const x = cx + Math.cos(angle) * radius;
        const y = cy + Math.sin(angle * 1.17) * radius * .68;
        ctx.beginPath();
        ctx.arc(x, y, node.kind === 0 ? 3.4 : 2.2, 0, Math.PI * 2);
        ctx.fillStyle = node.kind === 0 ? 'rgba(245,166,35,.9)' : 'rgba(22,163,255,.72)';
        ctx.fill();
        if (DATA.mode === 'advanced' && node.kind === 0) {{
          ctx.beginPath();
          ctx.moveTo(cx, cy);
          ctx.lineTo(x, y);
          ctx.strokeStyle = 'rgba(22,163,255,.08)';
          ctx.stroke();
        }}
      }}
      ctx.beginPath();
      ctx.arc(cx, cy, 74 + Math.sin(t * .004) * 8, 0, Math.PI * 2);
      ctx.strokeStyle = 'rgba(112,240,160,.62)';
      ctx.lineWidth = 2;
      ctx.stroke();
      ctx.font = '800 18px Inter, system-ui';
      ctx.fillStyle = 'rgba(238,247,255,.92)';
      ctx.textAlign = 'center';
      ctx.fillText(DATA.selectedGoal, cx, cy + 6);
      ctx.textAlign = 'left';
      ctx.fillStyle = 'rgba(245,166,35,.9)';
      ctx.fillRect(28, innerHeight - 10, (innerWidth - 56) * progress, 3);
      if (progress < 1) requestAnimationFrame(draw);
    }}
    requestAnimationFrame(draw);
  </script>
</body>
</html>
"""
