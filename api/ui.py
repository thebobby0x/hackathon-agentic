"""
Agent Registry UI — HTML dashboard served at /ui
Returns a styled HTML page showing all 5 agents with health, status, and live metrics.
Mount this router in api/main.py.
"""

from fastapi import APIRouter
from fastapi.responses import HTMLResponse
from registry.agent_registry import get_registry, AGENT_REGISTRY
from tools.event_tools import get_event_snapshot
import json

router = APIRouter()

@router.get("/ui", response_class=HTMLResponse)
async def agent_registry_ui():
    agents = get_registry()
    snapshot = get_event_snapshot()
    agents_json = json.dumps(agents, indent=2)
    snapshot_json = json.dumps(snapshot, indent=2)

    return HTMLResponse(content=f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>eventOS — Agent Fleet Registry</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Archivo:wght@400;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap');
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  :root {{
    --noir: #0F0C0E;
    --surface: #1A1618;
    --raised: #242028;
    --riptide: #5DCBD1;
    --rosa: #F8BDD8;
    --amber: #FBBF24;
    --teal: #0D9488;
    --dim: #6B6670;
    --muted: #9D99A3;
    --bone: #F0ECF4;
  }}
  body {{ background: var(--noir); color: var(--bone); font-family: 'Archivo', sans-serif; min-height: 100vh; }}
  header {{ border-bottom: 1px solid #2A272C; padding: 20px 32px; display: flex; align-items: center; justify-content: space-between; }}
  .logo {{ font-size: 18px; font-weight: 700; letter-spacing: -0.5px; }}
  .logo span {{ color: var(--riptide); }}
  .badge {{ background: rgba(93,203,209,0.12); color: var(--riptide); border: 1px solid rgba(93,203,209,0.3); border-radius: 20px; padding: 4px 12px; font-size: 11px; font-family: 'IBM Plex Mono', monospace; letter-spacing: 0.05em; }}
  .imex-badge {{ background: rgba(251,191,36,0.1); color: var(--amber); border-color: rgba(251,191,36,0.3); }}
  main {{ max-width: 1200px; margin: 0 auto; padding: 32px; }}
  h1 {{ font-size: 28px; font-weight: 700; margin-bottom: 4px; }}
  .subtitle {{ color: var(--muted); font-size: 14px; margin-bottom: 32px; }}
  .kpi-row {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 40px; }}
  .kpi {{ background: var(--surface); border: 1px solid #2A272C; border-radius: 10px; padding: 20px; }}
  .kpi-label {{ font-size: 11px; color: var(--dim); text-transform: uppercase; letter-spacing: 0.08em; font-family: 'IBM Plex Mono', monospace; margin-bottom: 8px; }}
  .kpi-value {{ font-size: 28px; font-weight: 700; color: var(--riptide); font-family: 'IBM Plex Mono', monospace; }}
  .kpi-sub {{ font-size: 12px; color: var(--muted); margin-top: 4px; }}
  h2 {{ font-size: 16px; font-weight: 600; color: var(--muted); text-transform: uppercase; letter-spacing: 0.08em; margin-bottom: 16px; font-family: 'IBM Plex Mono', monospace; }}
  .agents-grid {{ display: grid; gap: 16px; margin-bottom: 40px; }}
  .agent-card {{ background: var(--surface); border: 1px solid #2A272C; border-radius: 12px; padding: 24px; display: grid; grid-template-columns: 1fr auto; gap: 16px; align-items: start; transition: border-color 0.2s; }}
  .agent-card:hover {{ border-color: rgba(93,203,209,0.3); }}
  .agent-card.compliance {{ border-left: 3px solid #EF4444; }}
  .agent-name {{ font-size: 17px; font-weight: 700; margin-bottom: 4px; }}
  .agent-role {{ font-size: 12px; color: var(--riptide); font-family: 'IBM Plex Mono', monospace; text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 8px; }}
  .agent-desc {{ font-size: 13px; color: var(--muted); line-height: 1.6; margin-bottom: 12px; }}
  .tags {{ display: flex; gap: 6px; flex-wrap: wrap; }}
  .tag {{ background: var(--raised); color: var(--dim); border-radius: 4px; padding: 2px 8px; font-size: 11px; font-family: 'IBM Plex Mono', monospace; }}
  .agent-meta {{ text-align: right; min-width: 120px; }}
  .health {{ font-size: 32px; font-weight: 700; font-family: 'IBM Plex Mono', monospace; }}
  .health.good {{ color: var(--riptide); }}
  .health-label {{ font-size: 10px; color: var(--dim); text-transform: uppercase; letter-spacing: 0.08em; font-family: 'IBM Plex Mono', monospace; }}
  .status-dot {{ display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 6px; }}
  .status-dot.active {{ background: var(--riptide); box-shadow: 0 0 6px var(--riptide); animation: pulse 2s infinite; }}
  @keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.5; }} }}
  .status-text {{ font-size: 12px; color: var(--muted); font-family: 'IBM Plex Mono', monospace; margin-top: 4px; }}
  .task-count {{ font-size: 11px; color: var(--dim); margin-top: 8px; font-family: 'IBM Plex Mono', monospace; }}
  .tools-list {{ margin-top: 12px; }}
  .tools-title {{ font-size: 10px; color: var(--dim); text-transform: uppercase; letter-spacing: 0.08em; font-family: 'IBM Plex Mono', monospace; margin-bottom: 6px; }}
  .snapshot {{ background: var(--surface); border: 1px solid #2A272C; border-radius: 12px; padding: 24px; }}
  .snap-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-top: 16px; }}
  .snap-item {{ }}
  .snap-label {{ font-size: 11px; color: var(--dim); font-family: 'IBM Plex Mono', monospace; margin-bottom: 4px; }}
  .snap-value {{ font-size: 20px; font-weight: 700; font-family: 'IBM Plex Mono', monospace; color: var(--bone); }}
  footer {{ border-top: 1px solid #2A272C; padding: 20px 32px; margin-top: 40px; display: flex; justify-content: space-between; align-items: center; }}
  .footer-left {{ font-size: 12px; color: var(--dim); font-family: 'IBM Plex Mono', monospace; }}
  .footer-right {{ font-size: 12px; color: var(--dim); }}
  .api-links {{ display: flex; gap: 12px; margin-top: 8px; }}
  .api-link {{ color: var(--riptide); text-decoration: none; font-size: 12px; font-family: 'IBM Plex Mono', monospace; }}
  .api-link:hover {{ text-decoration: underline; }}
</style>
</head>
<body>
<header>
  <div class="logo">event<span>OS</span> · Agent Fleet</div>
  <div style="display:flex;gap:8px;align-items:center">
    <span class="badge">FORTIFIED ENTERPRISE FLEET</span>
    <span class="badge imex-badge">IMEX AMERICA · OCT 12–15</span>
  </div>
</header>

<main>
  <h1>Agent Registry</h1>
  <p class="subtitle">Central catalog of all agents — versioning, health, and real-time status</p>

  <div class="kpi-row">
    <div class="kpi">
      <div class="kpi-label">Agents Online</div>
      <div class="kpi-value">5 / 5</div>
      <div class="kpi-sub">All systems operational</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Meeting Confirmation</div>
      <div class="kpi-value">{snapshot['confirmation_rate_pct']}%</div>
      <div class="kpi-sub">{snapshot['confirmed_meetings']} of {snapshot['total_meetings']}</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Exhibitors</div>
      <div class="kpi-value">{snapshot['total_exhibitors']}</div>
      <div class="kpi-sub">{snapshot['unconfirmed_exhibitors']} unconfirmed</div>
    </div>
    <div class="kpi">
      <div class="kpi-label">Vendor Risk</div>
      <div class="kpi-value" style="color:{'var(--amber)' if snapshot['vendor_at_risk'] > 0 else 'var(--riptide)'}">{snapshot['vendor_at_risk']}</div>
      <div class="kpi-sub">vendors at risk</div>
    </div>
  </div>

  <h2>Fleet Agents</h2>
  <div class="agents-grid">
    {"".join(f'''
    <div class="agent-card {'compliance' if a['name'] == 'ComplianceAgent' else ''}">
      <div>
        <div class="agent-name">{a['name']}</div>
        <div class="agent-role">{a['role']}</div>
        <div class="agent-desc">{a['description']}</div>
        <div class="tags">{"".join(f'<span class="tag">{t}</span>' for t in a['tags'])}</div>
        <div class="tools-list">
          <div class="tools-title">Tools ({len(a['tools'])})</div>
          <div class="tags">{"".join(f'<span class="tag">{t}</span>' for t in a['tools'])}</div>
        </div>
      </div>
      <div class="agent-meta">
        <div class="health good">{a['health_score']:.0f}</div>
        <div class="health-label">health</div>
        <div class="status-text"><span class="status-dot active"></span>{a['status']}</div>
        <div class="task-count">v{a['version']}</div>
        <div class="task-count">{a['task_count']} tasks run</div>
      </div>
    </div>''' for a in agents)}
  </div>

  <h2>Live Event Snapshot</h2>
  <div class="snapshot">
    <div class="snap-grid">
      <div class="snap-item"><div class="snap-label">Total Meetings</div><div class="snap-value">{snapshot['total_meetings']:,}</div></div>
      <div class="snap-item"><div class="snap-label">VIP Attendees</div><div class="snap-value">{snapshot['vip_attendees']}</div></div>
      <div class="snap-item"><div class="snap-label">Total Attendees</div><div class="snap-value">{snapshot['total_attendees']:,}</div></div>
    </div>
    <div style="margin-top:16px">
      <div class="api-links">
        <a class="api-link" href="/agents">→ /agents JSON</a>
        <a class="api-link" href="/demo/snapshot">→ /demo/snapshot</a>
        <a class="api-link" href="/docs">→ API docs</a>
      </div>
    </div>
  </div>
</main>

<footer>
  <div class="footer-left">eventOS Agent Fleet v1.0.0 · Powered by Gemini 2.0 Flash + Google ADK</div>
  <div class="footer-right" style="font-size:11px;color:var(--dim);font-family:'IBM Plex Mono',monospace">Updated: {snapshot['timestamp']}</div>
</footer>

<script>
  // Auto-refresh KPIs every 30 seconds
  setTimeout(() => location.reload(), 30000);
</script>
</body>
</html>""")
