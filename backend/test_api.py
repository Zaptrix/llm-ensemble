import requests

res = requests.post("http://localhost:8000/api/run_ensemble", json={
    "objective": "test",
    "orchestrator": {"id": "1", "name": "gpt-3.5-turbo", "provider": "openai", "api_key": None, "base_url": None},
    "contestants": [
        {"id": "2", "name": "gpt-3.5-turbo", "provider": "openai", "api_key": None, "base_url": None},
        {"id": "3", "name": "gpt-3.5-turbo", "provider": "openai", "api_key": None, "base_url": None}
    ]
})
print("STATUS:", res.status_code)
print("TEXT:", res.text)
