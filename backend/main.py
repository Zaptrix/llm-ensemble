from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from models import ObjectiveRequest, EnsembleResponse, GlobalConfig
from engine import EnsembleEngine
import config
import uvicorn
import os

app = FastAPI(title="Ensemble API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/config", response_model=GlobalConfig)
async def get_config():
    """Returns the currently loaded .env config (excluding actual keys for security)."""
    cfg = config.load_config()
    # Mask the keys for security when returning to the frontend
    return GlobalConfig(
        openai_key="***" if cfg["openai_key"] else "",
        openai_url=cfg["openai_url"],
        anthropic_key="***" if cfg["anthropic_key"] else "",
        anthropic_url=cfg["anthropic_url"],
        gemini_key="***" if cfg["gemini_key"] else "",
        gemini_url=cfg["gemini_url"],
        ollama_url=cfg["ollama_url"]
    )

@app.post("/api/config")
async def save_config(new_config: GlobalConfig):
    """Saves the new config to the .env file."""
    # Convert Pydantic model to dict, exclude empty masked strings
    config_dict = {}
    for k, v in new_config.model_dump().items():
        if v and v != "***":
            config_dict[k] = v
            
    config.save_config(config_dict)
    return {"status": "success"}

@app.get("/api/models/ollama")
async def get_ollama_models():
    """Fetches a list of installed models from the configured Ollama base URL."""
    cfg = config.load_config()
    ollama_url = cfg.get("ollama_url", "http://localhost:11434/v1")
    
    # We strip the /v1 suffix if it exists to query the Ollama root API
    import httpx
    tag_url = ollama_url.split("/v1")[0] + "/api/tags"
    
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(tag_url)
            if response.status_code == 200:
                data = response.json()
                models = [model.get("name") for model in data.get("models", [])]
                return {"models": models}
    except Exception as e:
        print(f"Ollama fetch failed: {e}")
        
    # Return empty list if Ollama is unreachable
    return {"models": []}

from fastapi.responses import StreamingResponse
import json

@app.post("/api/run_ensemble")
async def run_ensemble(request: ObjectiveRequest):
    """
    Triggers the full Ensemble workflow and streams SSE to the client.
    """
    if len(request.contestants) != 2:
        raise HTTPException(status_code=400, detail="Ensemble requires exactly 2 contestant models.")
        
    async def event_generator():
        try:
            # Inject the .env API keys / Base URLs into the requests
            orchestrator = config.inject_config(request.orchestrator)
            contestants = [config.inject_config(c) for c in request.contestants]
            
            # Step 1: Generate Suite
            yield f"data: {json.dumps({'type': 'status', 'message': 'Generating Suite...'})}\n\n"
            suite = await EnsembleEngine.generate_suite(request.objective, orchestrator, contestants)
            yield f"data: {json.dumps({'type': 'suite', 'data': suite.model_dump()})}\n\n"
            
            # Step 2: Run Experts Concurrently
            yield f"data: {json.dumps({'type': 'status', 'message': 'Running Contestants Concurrent...'})}\n\n"
            expert_results = []
            
            from models import ExecutionResult
            async for chunk in EnsembleEngine.run_expert_phase_stream(suite, contestants):
                yield chunk
                # Reconstruct the results array so we can pass it to synthesis
                if '"type": "expert_results"' in chunk:
                    chunk_data = json.loads(chunk[6:]) # skip "data: "
                    expert_results = [ExecutionResult(**r) for r in chunk_data["data"]]
                    
            # Step 3: Blind Synthesis
            yield f"data: {json.dumps({'type': 'status', 'message': 'Synthesizing Consensus...'})}\n\n"
            async for chunk in EnsembleEngine.synthesize_stream(suite, expert_results, orchestrator, contestants):
                yield chunk
                
        except Exception as e:
            import traceback
            traceback.print_exc()
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")

# Mount the static frontend. Make sure this is at the END of the route definitions
# so it doesn't accidentally catch the /api routes.
app.mount("/", StaticFiles(directory="../frontend", html=True), name="frontend")

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
