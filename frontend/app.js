async function startEnsemble() {
  const objectiveText = document.getElementById("objective-text").value;

  // Gather Configs
  const orchestrator = {
    id: "orchestrator",
    provider: document.getElementById("orch-provider").value,
    name: document.getElementById("orch-model").value
  };

  const contestant1 = {
    id: "contestant_1",
    provider: document.getElementById("c1-provider").value,
    name: document.getElementById("c1-model").value
  };

  const contestant2 = {
    id: "contestant_2",
    provider: document.getElementById("c2-provider").value,
    name: document.getElementById("c2-model").value
  };

  // UI State Transition
  document.getElementById("config-panel").classList.add("hidden");
  document.getElementById("objective-panel").classList.add("hidden");
  document.getElementById("loading-view").classList.remove("hidden");
  document.getElementById("results-view").classList.add("hidden");
  document.getElementById("results-container").innerHTML = "";

  try {
    const response = await fetch("/api/run_ensemble", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        objective: objectiveText,
        orchestrator: orchestrator,
        contestants: [contestant1, contestant2]
      })
    });

    if (!response.ok) {
      throw new Error("Server Error");
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder("utf-8");
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      let lines = buffer.split('\n\n');
      buffer = lines.pop(); // keep the last partial chunk in the buffer

      for (let line of lines) {
        if (line.startsWith("data: ")) {
          let dataPayload = line.substring(6);
          try {
            let eventData = JSON.parse(dataPayload);
            handleStreamEvent(eventData, contestant1.name, contestant2.name);
          } catch (e) {
            console.error("Failed to parse chunk JSON", e, dataPayload);
          }
        }
      }
    }

    document.getElementById("loading-view").classList.add("hidden");

  } catch (error) {
    alert("Execution Failed: " + error.message);
    document.getElementById("config-panel").classList.remove("hidden");
    document.getElementById("objective-panel").classList.remove("hidden");
    document.getElementById("loading-view").classList.add("hidden");
  }
}

// Global state for ongoing stream texts
let streamTexts = {};
let timeouts = {};

function handleStreamEvent(event, m1Name, m2Name) {
  if (event.type === "status") {
    document.getElementById("loading-status").innerText = event.message;
  }
  else if (event.type === "suite") {
    // Transition to results view now that the suite is generated
    document.getElementById("loading-view").classList.add("hidden");
    document.getElementById("results-view").classList.remove("hidden");

    const container = document.getElementById("results-container");
    const suite = event.data;
    const promptTypes = ["control", "constraint", "trap"];
    const displayNames = { "control": "Control Task", "constraint": "Constraint Task", "trap": "Trap Task" };

    promptTypes.forEach(type => {
      const card = document.createElement("div");
      card.className = `glass-panel suite-card ${type}`;
      card.id = `card-${type}`;

      card.innerHTML = `
              <h2>${displayNames[type]}</h2>
              <div style="margin-bottom: 2rem; padding: 1rem; background: rgba(255,255,255,0.05); border-radius: 8px;">
                <strong>Prompt:</strong><br/>
                ${suite[type]}
              </div>
      
              <div class="versus-grid">
                <div>
                   <span class="model-badge">${m1Name}</span>
                   <div id="res-${type}-contestant_1" class="model-response markdown-body"></div>
                </div>
                <div>
                   <span class="model-badge">${m2Name}</span>
                   <div id="res-${type}-contestant_2" class="model-response markdown-body"></div>
                </div>
              </div>
      
              <div class="orchestrator-synthesis markdown-body" style="display:none;" id="synth-${type}-container">
                <h3>The Divergence Map & Scoreboard (Orchestrator Synthesis)</h3>
                <div id="synth-${type}"></div>
              </div>
            `;

      container.appendChild(card);
    });
  }
  else if (event.type === "expert_chunk") {
    let chunkID = `res-${event.prompt}-${event.model}`;
    if (!streamTexts[chunkID]) streamTexts[chunkID] = "";
    streamTexts[chunkID] += event.chunk;

    // Debounce markdown rendering for performance
    clearTimeout(timeouts[chunkID]);
    timeouts[chunkID] = setTimeout(() => {
      let el = document.getElementById(chunkID);
      if (el) {
        el.innerHTML = marked.parse(streamTexts[chunkID]);
        el.scrollTop = el.scrollHeight; // Auto-scroll
      }
    }, 100);
  }
  else if (event.type === "synth_chunk") {
    let synthId = `synth-${event.prompt}`;

    document.getElementById(`synth-${event.prompt}-container`).style.display = 'block';

    if (!streamTexts[synthId]) streamTexts[synthId] = "";
    streamTexts[synthId] += event.chunk;

    clearTimeout(timeouts[synthId]);
    timeouts[synthId] = setTimeout(() => {
      let el = document.getElementById(synthId);
      if (el) {
        // Decode the blinded tokens using the current UI selections
        const m1Name = document.getElementById('c1-model').value;
        const m2Name = document.getElementById('c2-model').value;

        let decodedText = streamTexts[synthId]
          .replaceAll("Model A", m1Name)
          .replaceAll("Model B", m2Name);

        el.innerHTML = marked.parse(decodedText);
      }
    }, 100);
  }
  else if (event.type === "error") {
    alert("Ensemble Engine Error: " + event.message);
  }
}

// --- Global API Settings Logic ---

document.addEventListener('DOMContentLoaded', loadApiConfig);

function openApiModal() {
  document.getElementById('api-modal').classList.remove('hidden');
}

function closeApiModal() {
  document.getElementById('api-modal').classList.add('hidden');
}

async function loadApiConfig() {
  try {
    const res = await fetch('/api/config');
    if (res.ok) {
      const config = await res.json();

      const setKeyUi = (id, val) => {
        const el = document.getElementById(id);
        if (val === "***") {
          el.value = "";
          el.placeholder = "•••••••••••••••• (Saved)";
        } else {
          el.value = val || "";
        }
      };

      setKeyUi('global-openai-key', config.openai_key);
      document.getElementById('global-openai-url').value = config.openai_url || "";

      setKeyUi('global-anthropic-key', config.anthropic_key);
      document.getElementById('global-anthropic-url').value = config.anthropic_url || "";

      setKeyUi('global-gemini-key', config.gemini_key);
      document.getElementById('global-gemini-url').value = config.gemini_url || "";

      document.getElementById('global-ollama-url').value = config.ollama_url || "";

      // If everything is completely empty, pop it open so they can onboard
      if (!config.openai_key && !config.anthropic_key && !config.gemini_key) {
        openApiModal();
      }
    }
  } catch (e) {
    console.error("Failed to load global config:", e);
  }
}

async function saveApiConfig() {
  const payload = {
    openai_key: document.getElementById('global-openai-key').value,
    openai_url: document.getElementById('global-openai-url').value,
    anthropic_key: document.getElementById('global-anthropic-key').value,
    anthropic_url: document.getElementById('global-anthropic-url').value,
    gemini_key: document.getElementById('global-gemini-key').value,
    gemini_url: document.getElementById('global-gemini-url').value,
    ollama_url: document.getElementById('global-ollama-url').value
  };

  try {
    const res = await fetch('/api/config', {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });

    if (res.ok) {
      closeApiModal();
      // Reload to mask keys
      loadApiConfig();
      // Also refresh the dynamic model lists now that keys/urls might have changed
      refreshAllModelOptions();
    } else {
      alert("Failed to save config.");
    }
  } catch (e) {
    alert("Error saving API configuration");
  }
}

// --- Dynamic Model Selection Logic ---

const defaultModels = {
  "openai": ["gpt-5.2-chat-latest-20260210", "gpt-5.2-high", "gpt-5.1-high", "gpt-4.5-preview", "gpt-4o", "chatgpt-4o-latest", "o3-mini", "o1", "o1-preview", "o1-mini", "gpt-4-turbo"],
  "anthropic": ["claude-opus-4-6", "claude-opus-4-6-thinking", "claude-sonnet-4-6", "claude-opus-4-5-20251101-thinking-32k", "claude-opus-4-5-20251101", "claude-3-7-sonnet-20250219", "claude-3-5-sonnet-20241022", "claude-3-5-haiku-20241022", "claude-3-opus-20240229"],
  "gemini": ["gemini-3.1-pro-preview", "gemini-3-pro", "gemini-3-flash", "gemini-3-flash (thinking-minimal)", "gemini-2.5-pro", "gemini-2.5-flash", "gemini-2.0-flash", "gemini-2.0-pro-exp-0205", "gemini-1.5-pro", "gemini-1.5-flash"],
  "ollama": [] // Will fetch dynamically
};

async function fetchOllamaModels() {
  try {
    const res = await fetch("/api/models/ollama");
    if (res.ok) {
      const data = await res.json();
      return data.models || [];
    }
  } catch (e) {
    console.warn("Could not fetch Ollama models", e);
  }
  return [];
}

async function updateModelOptions(providerSelectId, modelSelectId) {
  const provider = document.getElementById(providerSelectId).value;
  const modelSelect = document.getElementById(modelSelectId);

  // Remember previous selection if possible
  const prevValue = modelSelect.value;

  // Clear existing options
  modelSelect.innerHTML = '';

  let models = defaultModels[provider] || [];

  // Fetch Ollama lazily
  if (provider === "ollama") {
    const loadingOpt = document.createElement('option');
    loadingOpt.text = "Loading local models...";
    loadingOpt.value = "";
    modelSelect.add(loadingOpt);

    models = await fetchOllamaModels();
    modelSelect.innerHTML = ''; // clear loading message

    if (models.length === 0) {
      const noOpt = document.createElement('option');
      noOpt.text = "No local models found";
      noOpt.value = "";
      modelSelect.add(noOpt);
    }
  }

  // Populate dropdown
  models.forEach(m => {
    const option = document.createElement('option');
    option.value = m;
    option.text = m;
    modelSelect.add(option);
  });

  // Always add a custom manual entry option
  const customOpt = document.createElement('option');
  customOpt.value = "custom_entry";
  customOpt.text = "✏️ Enter Custom Model...";
  modelSelect.add(customOpt);

  // Restore previous if it still exists, otherwise default to first
  if (models.includes(prevValue)) {
    modelSelect.value = prevValue;
  } else if (models.length > 0) {
    modelSelect.value = models[0];
  }
}

function handleCustomModelSelection(e) {
  const selectEl = e.target;
  if (selectEl.value === "custom_entry") {
    const customName = prompt("Enter the exact ID of your custom model (e.g. 'gpt-4-vision-preview'):");
    if (customName && customName.trim() !== "") {
      // Add it as a permanent option in this dropdown session
      const option = document.createElement('option');
      option.value = customName.trim();
      option.text = customName.trim();
      // Insert it right before the custom_entry option
      selectEl.add(option, selectEl.options[selectEl.options.length - 1]);
      selectEl.value = customName.trim();
    } else {
      // Cancelled or empty: revert to first available model
      selectEl.selectedIndex = 0;
    }
  }
}

function refreshAllModelOptions() {
  updateModelOptions('orch-provider', 'orch-model');
  updateModelOptions('c1-provider', 'c1-model');
  updateModelOptions('c2-provider', 'c2-model');
}

// Attach listeners when DOM loads
document.addEventListener('DOMContentLoaded', () => {
  document.getElementById('orch-provider').addEventListener('change', () => updateModelOptions('orch-provider', 'orch-model'));
  document.getElementById('c1-provider').addEventListener('change', () => updateModelOptions('c1-provider', 'c1-model'));
  document.getElementById('c2-provider').addEventListener('change', () => updateModelOptions('c2-provider', 'c2-model'));

  // Listen for custom entry selections
  document.getElementById('orch-model').addEventListener('change', handleCustomModelSelection);
  document.getElementById('c1-model').addEventListener('change', handleCustomModelSelection);
  document.getElementById('c2-model').addEventListener('change', handleCustomModelSelection);

  // Initial population
  refreshAllModelOptions();
});
