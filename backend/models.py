from pydantic import BaseModel
from typing import List, Optional, Dict, Any

class ModelConfig(BaseModel):
    id: str                 # e.g., "model_1"
    name: str               # e.g., "claude-3-opus-20240229"
    provider: str           # e.g., "anthropic", "openai", "ollama"
    api_key: Optional[str] = None  # e.g., "sk-ant-..."
    base_url: Optional[str] = None # e.g., "http://localhost:11434/v1" for Ollama

class GlobalConfig(BaseModel):
    openai_key: Optional[str] = ""
    openai_url: Optional[str] = ""
    anthropic_key: Optional[str] = ""
    anthropic_url: Optional[str] = ""
    gemini_key: Optional[str] = ""
    gemini_url: Optional[str] = ""
    ollama_url: Optional[str] = ""

class ObjectiveRequest(BaseModel):
    objective: str
    orchestrator: ModelConfig
    contestants: List[ModelConfig] # Should be exactly 2 for Ensemble

class PromptSuite(BaseModel):
    control: str
    constraint: str
    trap: str

class Message(BaseModel):
    role: str
    content: str

class ExecutionResult(BaseModel):
    prompt_type: str        # 'control', 'constraint', or 'trap'
    model_id: str           # ties back to ModelConfig.id
    raw_response: str
    # Future reasoning traces will go here

class SynthesisResult(BaseModel):
    prompt_type: str        # 'control', 'constraint', or 'trap'
    orchestrator_answer: str
    divergence_map: str
    weighted_scoreboard: str
    final_consensus: str

class EnsembleResponse(BaseModel):
    suite: PromptSuite
    results: List[ExecutionResult]
    synthesis: List[SynthesisResult]
