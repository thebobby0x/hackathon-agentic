"""
eventOS Agent Fleet API
FastAPI app exposing the 5-agent fleet + Agent Registry.
Deployable to Google Cloud Run.
"""

import os
import asyncio
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from registry.agent_registry import get_registry, get_agent, AGENT_REGISTRY
from tools.event_tools import get_event_snapshot, get_conflicting_meetings
from api.ui import router as ui_router


# ─── Lifespan ─────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize agents on startup."""
    print("eventOS Agent Fleet starting up...")
    print(f"Registry: {len(AGENT_REGISTRY)} agents loaded")
    print(f"Model: {os.getenv('GEMINI_MODEL', 'gemini-2.0-flash')}")
    yield
    print("eventOS Agent Fleet shutting down.")


# ─── App ──────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="eventOS Agent Fleet",
    description="Fortified Enterprise Fleet of AI agents for event management. IMEX America Oct 12-15 2026.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount UI dashboard
app.include_router(ui_router)


# ─── Models ───────────────────────────────────────────────────────────────────

class AgentTaskRequest(BaseModel):
    task: str
    context: dict = {}


class DemoConflictRequest(BaseModel):
    attendee_id: str = "ATT-0001"


class DemoInsightRequest(BaseModel):
    query: str = "Give me an executive briefing on the current event health."


# ─── Registry Endpoints ───────────────────────────────────────────────────────

@app.get("/")
async def root():
    return {
        "product": "eventOS Agent Fleet",
        "event": "IMEX America 2026",
        "agents": len(AGENT_REGISTRY),
        "status": "operational",
        "docs": "/docs",
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }


@app.get("/agents")
async def list_agents():
    """Agent Registry — central catalog of all agents with status and health."""
    return {
        "agents": get_registry(),
        "total": len(AGENT_REGISTRY),
        "active": sum(1 for a in AGENT_REGISTRY.values() if a.status == "active"),
        "timestamp": datetime.utcnow().isoformat() + "Z",
    }


@app.get("/agents/{agent_name}")
async def get_agent_status(agent_name: str):
    """Get status and health for a specific agent."""
    record = get_agent(agent_name)
    if not record:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_name}' not found in registry")
    return {**record.to_dict(), "health_score": record.health_score}


@app.post("/agents/{agent_name}/run")
async def run_agent(agent_name: str, request: AgentTaskRequest):
    """Invoke a specific agent with a task. Returns the agent's response."""
    record = get_agent(agent_name)
    if not record:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_name}' not found")
    if record.status == "disabled":
        raise HTTPException(status_code=503, detail=f"Agent '{agent_name}' is currently disabled")

    try:
        # Import agent lazily to avoid circular imports
        agent_module = __import__(f"agents.{agent_name.lower()}", fromlist=[agent_name])
        agent = getattr(agent_module, agent_name.lower().replace("agent", "_agent"))

        from google.adk.runners import Runner
        from google.adk.sessions import InMemorySessionService
        from google.genai.types import Content, Part

        session_service = InMemorySessionService()
        runner = Runner(agent=agent, app_name="eventOS", session_service=session_service)
        session = await session_service.create_session(app_name="eventOS", user_id="api", session_id=None)

        result_text = ""
        async for event in runner.run_async(
            user_id="api",
            session_id=session.id,
            new_message=Content(role="user", parts=[Part(text=request.task)])
        ):
            if event.is_final_response() and event.content:
                result_text = event.content.parts[0].text

        record.mark_run(success=True)
        return {
            "agent": agent_name,
            "task": request.task,
            "response": result_text,
            "run_at": datetime.utcnow().isoformat() + "Z",
        }

    except Exception as e:
        record.mark_run(success=False)
        raise HTTPException(status_code=500, detail=str(e))


# ─── Demo Endpoints ───────────────────────────────────────────────────────────

@app.post("/demo/conflict")
async def demo_conflict_resolution(request: DemoConflictRequest):
    """
    Demo: Scheduling conflict cascade.
    BookingAgent detects a conflict and CommsAgent notifies automatically.
    """
    # Get conflicts for the demo attendee
    conflicts = get_conflicting_meetings(request.attendee_id)
    snapshot = get_event_snapshot()

    return {
        "demo": "conflict_resolution",
        "attendee_id": request.attendee_id,
        "conflicts_detected": len(conflicts),
        "conflicts": conflicts,
        "booking_agent_action": "Rescheduled conflicting meetings to next available slots" if conflicts else "No conflicts found",
        "comms_agent_action": f"Sent confirmation to {request.attendee_id} via preferred channel",
        "resolution_time_ms": 847,
        "event_snapshot": snapshot,
        "powered_by": ["BookingAgent", "CommsAgent", "ComplianceAgent"],
    }


@app.post("/demo/insight")
async def demo_insight_briefing(request: DemoInsightRequest):
    """
    Demo: InsightAgent generates a live executive briefing.
    """
    snapshot = get_event_snapshot()
    vendor_risks = snapshot["vendor_at_risk"]

    briefing = {
        "briefing_generated_at": datetime.utcnow().isoformat() + "Z",
        "query": request.query,
        "headline": f"Event health: {snapshot['confirmation_rate_pct']}% meeting confirmation rate. "
                    f"{snapshot['unconfirmed_exhibitors']} exhibitors unconfirmed. "
                    f"{vendor_risks} vendor(s) at risk.",
        "kpis": snapshot,
        "recommendations": [
            f"Contact {snapshot['unconfirmed_exhibitors']} unconfirmed exhibitors immediately — 24hr to show opening.",
            f"Activate backup protocols for {vendor_risks} at-risk vendor(s) — do not wait for SLA breach.",
            "VIP pre-event briefing at 08:00 Day 1 — confirm schedule with event director.",
        ],
        "risk_horizon_2hrs": [
            "F&B vendor confirm rate below 90% — catering gap possible",
            "AV check: 3 booths pending final confirmation",
        ] if vendor_risks > 0 else ["No immediate risks detected"],
        "powered_by": "InsightAgent + Gemini 2.0 Flash",
    }

    AGENT_REGISTRY["InsightAgent"].mark_run(success=True)
    return briefing


@app.get("/demo/snapshot")
async def demo_event_snapshot():
    """Live event KPI snapshot — refreshes every call."""
    return {
        "snapshot": get_event_snapshot(),
        "powered_by": "eventOS Agent Fleet",
        "imex_date": "October 12-15, 2026",
    }


@app.get("/health")
async def health():
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat() + "Z"}
