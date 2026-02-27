from fastapi import FastAPI
import uvicorn

app = FastAPI()

@app.get("/api/tags")
def tags():
    return {
        "models": [
            {"name": "llama3:latest"},
            {"name": "mistral:instruct"},
            {"name": "phi3:mini"}
        ]
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=11434)
