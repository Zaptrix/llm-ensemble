from models import ModelConfig, ObjectiveRequest, PromptSuite, ExecutionResult, SynthesisResult, EnsembleResponse, Message
from client import OpenAICompatibleClient
import asyncio
import uuid

class EnsembleEngine:
    
    @staticmethod
    async def generate_suite(objective: str, orchestrator: ModelConfig, contestants: list[ModelConfig]) -> PromptSuite:
        """
        Uses the orchestrator to break the user's objective into a 3-Prompt Suite, tailored to the specific models being tested.
        """
        model_names = " vs ".join([f"{c.provider} {c.name}" for c in contestants])
        
        system_prompt = f"You are a senior AI benchmark engineer. The user is evaluating {model_names}. You must generate exactly 3 prompts based on their objective to stress-test these specific models and highlight their architectural differences. Output MUST be valid JSON with keys: 'control', 'constraint', 'trap'."
        
        if not objective or not objective.strip():
            user_prompt = "The user has not provided a specific objective. Please invent a fascinating, highly complex coding or reasoning task that will perfectly highlight the architectural differences and distinct capabilities of these two specific models. Generate the tailored suite based on this invented objective."
        else:
            user_prompt = f"Objective: {objective}\nGenerate the tailored suite."
        
        # We will do a generic call here, assuming the orchestrator returns valid JSON format
        # In a production app, we would use structured outputs if supported, or strict parsing.
        response_text = await OpenAICompatibleClient.chat_completion(
            orchestrator, 
            [
                Message(role="system", content=system_prompt),
                Message(role="user", content=user_prompt)
            ]
        )
        
        # Simplistic parsing for the MVP
        try:
            import json
            # Try to strip markdown JSON blocks if present
            s = response_text.strip()
            if s.startswith("```json"):
                s = s[7:-3]
            elif s.startswith("```"):
                s = s[3:-3]
                
            data = json.loads(s)
            return PromptSuite(
                control=data.get("control", objective),
                constraint=data.get("constraint", objective + " with constraints"),
                trap=data.get("trap", objective + " as a trick question")
            )
        except Exception as e:
            # Fallback
            print("Failed to parse suite:", e)
            return PromptSuite(
                control=f"[Control] {objective}",
                constraint=f"[Constraint] {objective} (Adhere strictly to style logic)",
                trap=f"[Trap] {objective} (Find the conflicting edge case)"
            )

    @staticmethod
    async def run_expert_phase_stream(suite: PromptSuite, models: list[ModelConfig]):
        """
        Runs the 3-Prompt suite concurrently and yields multiplexed text chunks.
        Returns the final ExecutionResults when fully complete.
        """
        queue = asyncio.Queue()
        results_store = []
        
        async def _stream_single(model: ModelConfig, p_type: str, p_text: str):
            full_text = ""
            async for chunk in OpenAICompatibleClient.chat_completion_stream(
                model, [Message(role="user", content=p_text)]
            ):
                full_text += chunk
                await queue.put({"type": "expert_chunk", "prompt": p_type, "model": model.id, "chunk": chunk})
            
            # Save final result
            results_store.append(ExecutionResult(prompt_type=p_type, model_id=model.id, raw_response=full_text))
            await queue.put(None) # Sentinel value for this task
            
        # Spawn tasks
        tasks = []
        for p_type, p_text in [("control", suite.control), ("constraint", suite.constraint), ("trap", suite.trap)]:
            for model in models:
                tasks.append(asyncio.create_task(_stream_single(model, p_type, p_text)))
                
        # Consume queue
        active_tasks = len(tasks)
        while active_tasks > 0:
            item = await queue.get()
            if item is None:
                active_tasks -= 1
            else:
                import json
                yield f"data: {json.dumps(item)}\n\n"
                
        # Yield the final results list after generation is complete
        yield f"data: {json.dumps({'type': 'expert_results', 'data': [r.model_dump() for r in results_store]})}\n\n"

    @staticmethod
    async def synthesize_stream(suite: PromptSuite, expert_results: list[ExecutionResult], orchestrator: ModelConfig, contestants: list[ModelConfig]):
        """
        Blinded review phase. Yields multiplexed synthesis streams.
        """
        by_type = {"control": [], "constraint": [], "trap": []}
        for res in expert_results:
            by_type[res.prompt_type].append(res)
            
        queue = asyncio.Queue()
        
        async def _synth_single(p_type: str, p_text: str, results: list[ExecutionResult]):
            blind_text = f"Prompt that was asked:\n{p_text}\n\nHere are the answers from the models:\n\n"
            
            # Blind the Orchestrator with simple 'Model A' and 'Model B' tokens
            blind_aliases = {}
            for idx, c in enumerate(contestants):
                label = "Model A" if idx == 0 else "Model B"
                blind_aliases[c.id] = label
                
            for res in results:
                alias = blind_aliases.get(res.model_id, "Unknown Model")
                blind_text += f"Answer from {alias}:\n{res.raw_response}\n\n"
                
            system_prompt = (
                "You are the Senior Orchestrator Judge evaluating two AI models. Analyze their answers blindly.\n"
                "1. Provide a 'Divergence Map' detailing where their logic diverges.\n"
                "2. Provide a 'Weighted Scoreboard' formatted STRICTLY as a Markdown table.\n"
                "DO NOT include any arbitrary headers like 'The Reasoning Ledger'. The output must ONLY be the Divergence Map text and the final Markdown table.\n"
                "Use EXACTLY 'Model A' and 'Model B' in the table headers and text."
            )
            
            async for chunk in OpenAICompatibleClient.chat_completion_stream(
                orchestrator,
                [Message(role="system", content=system_prompt), Message(role="user", content=blind_text)]
            ):
                await queue.put({"type": "synth_chunk", "prompt": p_type, "chunk": chunk})
                
            await queue.put(None)
            
        tasks = []
        for p_type, p_text in [("control", suite.control), ("constraint", suite.constraint), ("trap", suite.trap)]:
            tasks.append(asyncio.create_task(_synth_single(p_type, p_text, by_type[p_type])))
            
        active_tasks = len(tasks)
        while active_tasks > 0:
            item = await queue.get()
            if item is None:
                active_tasks -= 1
            else:
                import json
                yield f"data: {json.dumps(item)}\n\n"
