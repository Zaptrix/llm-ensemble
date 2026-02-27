import httpx
from typing import List, Dict, Any, Optional
from models import ModelConfig, Message
import asyncio
import json

class OpenAICompatibleClient:
    """
    A unified HTTP client for interacting with any OpenAI-compatible API 
    (including OpenAI, Ollama, vLLM, and LiteLLM proxies).
    """
    
    @staticmethod
    async def chat_completion(
        config: ModelConfig, 
        messages: List[Message], 
        temperature: float = 0.7,
        max_tokens: int = 8000
    ) -> Optional[str]:
        """
        Sends an async chat completion request to the configured provider.
        """
        # Define defaults based on the provider
        base_url = config.base_url
        headers = {
            "Content-Type": "application/json"
        }
        
        # Anthropic requires different headers/base_url if queried directly via their API.
        # However, for an "OpenAI-compatible" architecture without LiteLLM, 
        # we either require the user to use an OpenAI-compatible endpoint (like Ollama or a local proxy)
        # OR we build specific shims here for the big 3. Let's build shims to ensure it works natively 
        # for Anthropic and Gemini without forcing the user to host their own proxy.
        
        payload = {
            "model": config.name,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
            "max_tokens": max_tokens
        }

        # --- SHIM LOGIC ---
        if config.provider.lower() == "openai":
            base_url = base_url or "https://api.openai.com/v1"
            headers["Authorization"] = f"Bearer {config.api_key}"
            endpoint = f"{base_url}/chat/completions"
            
        elif config.provider.lower() == "anthropic":
            # Anthropic Messages API is NOT fully OpenAI compatible out of the box
            base_url = base_url or "https://api.anthropic.com/v1"
            headers["x-api-key"] = config.api_key
            headers["anthropic-version"] = "2023-06-01"
            endpoint = f"{base_url}/messages"
            
            # Anthropic requires max_tokens at the top level, and system prompts separated
            system_msg = ""
            anthropic_messages = []
            for m in messages:
                if m.role == "system":
                    system_msg = m.content
                else:
                    anthropic_messages.append({"role": m.role, "content": m.content})
            
            payload = {
                "model": config.name,
                "max_tokens": max_tokens,
                "temperature": temperature,
                "system": system_msg,
                "messages": anthropic_messages
            }
            
        elif config.provider.lower() == "gemini":
            # Google Gemini REST API
            base_url = base_url or "https://generativelanguage.googleapis.com/v1beta"
            endpoint = f"{base_url}/models/{config.name}:generateContent"
            headers["x-goog-api-key"] = config.api_key
            
            # Convert to Gemini format
            contents = []
            system_instruction = None
            
            for m in messages:
                if m.role == "system":
                    system_instruction = {"parts": [{"text": m.content}]}
                else:
                    role = "user" if m.role == "user" else "model"
                    contents.append({"role": role, "parts": [{"text": m.content}]})
                
            payload = {
                "contents": contents,
                "generationConfig": {
                    "temperature": temperature,
                    "maxOutputTokens": max_tokens
                }
            }
            if system_instruction:
                payload["systemInstruction"] = system_instruction
            
        else:
            # Default to raw OpenAI-compatible (Ollama, vLLM, standard open-source formats)
            base_url = base_url or "http://localhost:11434/v1" # Defualt Ollama
            if config.api_key:
                 headers["Authorization"] = f"Bearer {config.api_key}"
            endpoint = f"{base_url}/chat/completions"


        # --- EXECUTE REQUEST ---
        async with httpx.AsyncClient(timeout=120.0) as client:
            try:
                response = await client.post(endpoint, headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
                
                # Parse response based on provider
                if config.provider.lower() == "anthropic":
                    return data.get("content", [{}])[0].get("text", "")
                elif config.provider.lower() == "gemini":
                    return data.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")
                else:
                    # OpenAI standard
                    return data.get("choices", [{}])[0].get("message", {}).get("content", "")
                    
            except httpx.HTTPStatusError as e:
                print(f"HTTP error for {config.name}: {e.response.status_code}")
                print(f"Request URL: {e.request.url}")
                print(f"Response Body: {e.response.text}")
                return f"Error: API returned status code {e.response.status_code}"
            except Exception as e:
                print(f"Exception for {config.name}: {str(e)}")
                return f"Error: Failed to connect to {config.name}"

    @staticmethod
    async def chat_completion_stream(
        config: ModelConfig, 
        messages: List[Message], 
        temperature: float = 0.7,
        max_tokens: int = 8000
    ):
        """
        Yields text chunks as they arrive from the provider's streaming API.
        """
        base_url = config.base_url
        headers = {"Content-Type": "application/json", "Accept": "text/event-stream"}
        
        payload = {
            "model": config.name,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True
        }

        # --- SHIM LOGIC ---
        if config.provider.lower() == "openai":
            base_url = base_url or "https://api.openai.com/v1"
            headers["Authorization"] = f"Bearer {config.api_key}"
            endpoint = f"{base_url}/chat/completions"
            
        elif config.provider.lower() == "anthropic":
            base_url = base_url or "https://api.anthropic.com/v1"
            headers["x-api-key"] = config.api_key
            headers["anthropic-version"] = "2023-06-01"
            endpoint = f"{base_url}/messages"
            
            system_msg = ""
            anthropic_messages = []
            for m in messages:
                if m.role == "system":
                    system_msg = m.content
                else:
                    anthropic_messages.append({"role": m.role, "content": m.content})
            
            payload = {
                "model": config.name,
                "max_tokens": max_tokens,
                "temperature": temperature,
                "stream": True,
                "system": system_msg,
                "messages": anthropic_messages
            }
            
        elif config.provider.lower() == "gemini":
            base_url = base_url or "https://generativelanguage.googleapis.com/v1beta"
            endpoint = f"{base_url}/models/{config.name}:streamGenerateContent?alt=sse"
            headers["x-goog-api-key"] = config.api_key
            
            contents = []
            system_instruction = None
            for m in messages:
                if m.role == "system":
                    system_instruction = {"parts": [{"text": m.content}]}
                else:
                    role = "user" if m.role == "user" else "model"
                    contents.append({"role": role, "parts": [{"text": m.content}]})
                
            payload = {
                "contents": contents,
                "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens}
            }
            if system_instruction:
                payload["systemInstruction"] = system_instruction
            
        else:
            # Default OpenAI-compatible
            base_url = base_url or "http://localhost:11434/v1" 
            if config.api_key:
                 headers["Authorization"] = f"Bearer {config.api_key}"
            endpoint = f"{base_url}/chat/completions"

        # --- EXECUTE STREAM ---
        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream("POST", endpoint, headers=headers, json=payload) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line:
                        continue
                        
                    # Gemini might not always use "data:" strictly for every variant, but with ?alt=sse it does
                    if line.startswith("data: "):
                        body = line[6:].strip()
                        if body == "[DONE]":
                            break
                        try:
                            chunk = json.loads(body)
                            provider = config.provider.lower()
                            
                            if provider == "anthropic":
                                if chunk.get("type") == "content_block_delta":
                                    yield chunk["delta"].get("text", "")
                            elif provider == "gemini":
                                parts = chunk.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])
                                if len(parts) > 0:
                                    yield parts[0].get("text", "")
                            else:
                                # Standard OpenAI Format
                                deltas = chunk.get("choices", [{}])[0].get("delta", {})
                                yield deltas.get("content", "")
                        except json.JSONDecodeError:
                            pass
