import os
import dotenv
from pathlib import Path

# Path to the .env file in the backend directory
ENV_PATH = Path(__file__).parent / ".env"

def load_config():
    """Loads current keys/urls from .env"""
    dotenv.load_dotenv(dotenv_path=ENV_PATH)
    return {
        "openai_key": os.getenv("OPENAI_API_KEY", ""),
        "openai_url": os.getenv("OPENAI_BASE_URL", ""),
        "anthropic_key": os.getenv("ANTHROPIC_API_KEY", ""),
        "anthropic_url": os.getenv("ANTHROPIC_BASE_URL", ""),
        "gemini_key": os.getenv("GEMINI_API_KEY", ""),
        "gemini_url": os.getenv("GEMINI_BASE_URL", ""),
        "ollama_url": os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
    }

def save_config(config_data: dict):
    """Saves keys/urls to the .env file"""
    if not ENV_PATH.exists():
        ENV_PATH.touch()
        
    # Map frontend keys to correct .env variable names
    key_mapping = {
        "openai_key": "OPENAI_API_KEY",
        "openai_url": "OPENAI_BASE_URL",
        "anthropic_key": "ANTHROPIC_API_KEY",
        "anthropic_url": "ANTHROPIC_BASE_URL",
        "gemini_key": "GEMINI_API_KEY",
        "gemini_url": "GEMINI_BASE_URL",
        "ollama_url": "OLLAMA_BASE_URL"
    }
        
    for key, value in config_data.items():
        if value is not None:
             env_var_name = key_mapping.get(key)
             if env_var_name:
                 dotenv.set_key(dotenv_path=ENV_PATH, key_to_set=env_var_name, value_to_set=value)
    
    # Reload into current process environment
    dotenv.load_dotenv(dotenv_path=ENV_PATH, override=True)

def inject_config(model_config):
    """
    Takes a ModelConfig (with potentially empty api_key/base_url) 
    and injects the global .env values into it before execution.
    """
    global_cfg = load_config()
    provider = model_config.provider.lower()
    
    if provider == "openai":
        model_config.api_key = model_config.api_key or global_cfg["openai_key"]
        model_config.base_url = model_config.base_url or global_cfg["openai_url"]
    elif provider == "anthropic":
        model_config.api_key = model_config.api_key or global_cfg["anthropic_key"]
        model_config.base_url = model_config.base_url or global_cfg["anthropic_url"]
    elif provider == "gemini":
        model_config.api_key = model_config.api_key or global_cfg["gemini_key"]
        model_config.base_url = model_config.base_url or global_cfg["gemini_url"]
    elif provider == "ollama":
        model_config.base_url = model_config.base_url or global_cfg["ollama_url"]
        
    return model_config
