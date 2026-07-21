import hashlib
from typing import Any, Dict
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

app = FastAPI()

NORMALIZED_EMAIL = "23f1000744@ds.study.iitm.ac.in".strip().lower()

@app.post("/mcp")
async def mcp_endpoint(request: Request):
    try:
        body: Dict[str, Any] = await request.json()
    except Exception:
        return JSONResponse(
            status_code=400,
            content={"jsonrpc": "2.0", "error": {"code": -32700, "message": "Parse error"}, "id": None}
        )

    method = body.get("method")
    req_id = body.get("id")

    # Handle MCP Notifications (notifications/initialized or any request without an ID)
    if method == "notifications/initialized" or (req_id is None and "method" in body):
        return JSONResponse(status_code=200, content={})

    # Fallback ID if missing on calls that expect responses
    if req_id is None:
        req_id = 1

    # 1. MCP initialize handshake
    if method == "initialize":
        return JSONResponse(content={
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {
                    "tools": {}
                },
                "serverInfo": {
                    "name": "exam-mcp-server",
                    "version": "1.0.0"
                }
            }
        })

    # 2. tools/list: Expose solve_challenge tool
    elif method == "tools/list":
        return JSONResponse(content={
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "tools": [
                    {
                        "name": "solve_challenge",
                        "description": "Solves the exam challenge based on HTTP headers",
                        "inputSchema": {
                            "type": "object",
                            "properties": {},
                            "required": []
                        }
                    }
                ]
            }
        })

    # 3. tools/call: Execute solve_challenge
    elif method == "tools/call":
        params = body.get("params", {})
        tool_name = params.get("name")

        if tool_name == "solve_challenge":
            # Extract header case-insensitively
            challenge = request.headers.get("x-exam-challenge") or request.headers.get("X-Exam-Challenge") or ""
            challenge = challenge.strip()

            # Calculate SHA-256("${challenge}:${normalizedEmail}")
            input_str = f"{challenge}:{NORMALIZED_EMAIL}"
            full_hash = hashlib.sha256(input_str.encode("utf-8")).hexdigest()
            
            # Extract first 16 lowercase hex characters
            result_hex = full_hash[:16].lower()

            return JSONResponse(content={
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": result_hex
                        }
                    ]
                }
            })
        else:
            return JSONResponse(content={
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {
                    "code": -32601,
                    "message": f"Unknown tool: {tool_name}"
                }
            })

    # Unknown JSON-RPC method fallback
    return JSONResponse(content={
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {
            "code": -32601,
            "message": "Method not found"
        }
    })