from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.catalog import CATALOG
from app.sessions import Sessions
from app.loom_client import LoomClient, LoomAPIError
from app.planner import plan
from app.executor import execute, canvas_tools

settings = get_settings()
sessions = Sessions(settings.session_ttl_minutes)
app = FastAPI(title="Nexus Agentic Layer", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

def token_from(auth):
    if not auth or not auth.lower().startswith("bearer ") or not auth[7:].strip():
        raise HTTPException(401, "Loom bearer token required")
    return auth[7:].strip()

def get_cid(cid, token):
    try:
        return sessions.get(cid, token)
    except PermissionError:
        raise HTTPException(404, "Conversation not found")

def client_for(token):
    return LoomClient(settings.loom_api_base_url, token, settings.loom_timeout_seconds)

@app.get("/health")
async def health():
    return {"status": "ok", "gemini_configured": bool(settings.gemini_api_key)}

@app.get("/v1/tools")
async def tools():
    return CATALOG

@app.post("/v1/execute")
async def execute_prompt(body: dict, authorization: str | None = Header(default=None)):
    token = token_from(authorization)
    try:
        canvas_id = int(body["canvas_id"])
        message = str(body["message"])
    except (KeyError, TypeError, ValueError):
        raise HTTPException(422, "canvas_id and message are required")
    if not message.strip() or len(message) > 12000:
        raise HTTPException(422, "Message must contain 1-12000 characters")

    cid = get_cid(body.get("conversation_id"), token)
    client = client_for(token)
    try:
        instances = await canvas_tools(client, canvas_id)
        history = sessions.data[cid]["messages"]
        result = await plan(message, canvas_id, cid, instances, history, settings)
        sessions.add(cid, "user", message)

        if result["requires_confirmation"]:
            sessions.save(cid, result["plan_id"], {"plan": result})
            return {"plan": result, "results": [], "completed": False}

        outputs = []
        for action in result["actions"]:
            try:
                data = await execute(client, canvas_id, action)
                outputs.append({
                    "action_id": action["id"],
                    "status": "succeeded",
                    "message": "Action completed",
                    "data": data,
                })
            except Exception as error:
                outputs.append({
                    "action_id": action["id"],
                    "status": "failed",
                    "message": str(error),
                })
                break

        succeeded = sum(item["status"] == "succeeded" for item in outputs)
        if outputs:
            result["assistant_message"] += f"\n\nCompleted {succeeded} action(s)."
        sessions.add(cid, "assistant", result["assistant_message"])
        return {
            "plan": result,
            "results": outputs,
            "completed": bool(outputs) and all(item["status"] == "succeeded" for item in outputs),
        }
    except LoomAPIError as error:
        raise HTTPException(error.status_code or 502, error.details or str(error))
    finally:
        await client.close()

@app.post("/v1/confirm")
async def confirm(body: dict, authorization: str | None = Header(default=None)):
    token = token_from(authorization)
    cid = get_cid(body.get("conversation_id"), token)
    if body.get("confirmed") is not True:
        raise HTTPException(400, "Explicit confirmation required")

    plan_id = body.get("plan_id")
    entry = sessions.data[cid]["plans"].get(plan_id)
    if not entry:
        raise HTTPException(404, "Pending plan not found or expired")

    result = entry["plan"]
    try:
        canvas_id = int(body.get("canvas_id", 0))
    except (TypeError, ValueError):
        raise HTTPException(422, "Valid canvas_id is required")
    if canvas_id != result["canvas_id"]:
        raise HTTPException(400, "Canvas mismatch")

    # Consume the pending plan only after ownership and canvas checks succeed.
    sessions.data[cid]["plans"].pop(plan_id, None)
    client = client_for(token)
    outputs = []
    try:
        await canvas_tools(client, canvas_id)
        for action in result["actions"]:
            try:
                data = await execute(client, canvas_id, action)
                outputs.append({
                    "action_id": action["id"],
                    "status": "succeeded",
                    "message": "Confirmed action completed",
                    "data": data,
                })
            except Exception as error:
                outputs.append({
                    "action_id": action["id"],
                    "status": "failed",
                    "message": str(error),
                })
                break

        succeeded = sum(item["status"] == "succeeded" for item in outputs)
        result["requires_confirmation"] = False
        if outputs:
            result["assistant_message"] += f"\n\nCompleted {succeeded} confirmed action(s)."
        else:
            result["assistant_message"] += "\n\nNo action was executed."
        sessions.add(cid, "assistant", result["assistant_message"])
        return {
            "plan": result,
            "results": outputs,
            "completed": bool(outputs) and all(item["status"] == "succeeded" for item in outputs),
        }
    except LoomAPIError as error:
        raise HTTPException(error.status_code or 502, error.details or str(error))
    finally:
        await client.close()

@app.post("/v1/cancel")
async def cancel(body: dict, authorization: str | None = Header(default=None)):
    token = token_from(authorization)
    cid = get_cid(body.get("conversation_id"), token)
    plan_id = body.get("plan_id")
    entry = sessions.data[cid]["plans"].get(plan_id)
    if not entry:
        raise HTTPException(404, "Pending plan not found or expired")

    result = entry["plan"]
    try:
        canvas_id = int(body.get("canvas_id", 0))
    except (TypeError, ValueError):
        raise HTTPException(422, "Valid canvas_id is required")
    if canvas_id != result["canvas_id"]:
        raise HTTPException(400, "Canvas mismatch")

    client = client_for(token)
    try:
        await canvas_tools(client, canvas_id)
        sessions.data[cid]["plans"].pop(plan_id, None)
        message = "Cancelled. No changes were made."
        sessions.add(cid, "assistant", message)
        return {"cancelled": True, "message": message}
    except LoomAPIError as error:
        raise HTTPException(error.status_code or 502, error.details or str(error))
    finally:
        await client.close()

@app.get("/v1/sessions/{conversation_id}")
async def session(conversation_id: str, authorization: str | None = Header(default=None)):
    token = token_from(authorization)
    cid = get_cid(conversation_id, token)
    return {"conversation_id": cid, "messages": sessions.data[cid]["messages"]}

@app.delete("/v1/sessions/{conversation_id}")
async def delete_session(conversation_id: str, authorization: str | None = Header(default=None)):
    token = token_from(authorization)
    cid = get_cid(conversation_id, token)
    sessions.data.pop(cid, None)
    return {"deleted": True}
