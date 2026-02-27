# Ensemble

**Multi-Perspective LLM Judge**  
*Built by Don Cuddihee with Python*

Ensemble (formerly ReflectiveMultiChat) is a powerful, premium web application designed to rigorously test and evaluate Large Language Models (LLMs) head-to-head. It generates multiple responses to a single user query, allowing a Senior Orchestrator model to blindly review the outputs, identify logical divergences, and construct a Weighted Scorecard comparing the models.

## 🚀 Features (v2.0.0)

- **Real-Time SSE Streaming:** Watch Model A, Model B, and the Orchestrator synthesize their reasoning token-by-token in real time.
- **Dynamic 3-Prompt Suite:** The Orchestrator invents hyper-complex coding constraints and trap questions precisely tailored to the specific architectures of the two models you choose to evaluate.
- **True Blind Synthesis:** The Orchestrator conducts its final evaluation blindly without knowing the true identity of the models, ensuring zero bias.
- **Persistent BYOK Configuration:** Connect directly to OpenAI, Anthropic, and Google Gemini via your own API keys. Keys securely persist in a local `.env` and never leave your machine.
- **Local Model Support:** Full support for local Ollama and vLLM models via configurable Base URLs. The UI dynamically fetches your local installed models.

## 🛠️ Prerequisites

- Python 3.9+
- [Ollama](https://ollama.com/) (Optional, for local models)

## 📦 Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/Zaptrix/llm-ensemble.git
   cd llm-ensemble/backend
   ```

2. Install the required Python backend dependencies:
   ```bash
   pip install -r requirements.txt
   ```
   *(Note: Ensure you have `fastapi`, `uvicorn`, `httpx`, `python-dotenv`, and `pydantic` installed)*

## 🚦 Usage

1. Start the FastAPI backend server:
   ```bash
   cd backend
   python -m uvicorn main:app --host 0.0.0.0 --port 8000
   ```

2. Open your web browser and navigate to:
   ```
   http://localhost:8000
   ```

3. **Configure API Keys:** Click the `⚙️ API Settings` button in the top right to securely add your OpenAI, Anthropic, or Gemini keys (or set your local Ollama URL).
4. **Select Models:** Pick your Orchestrator (the judge), Model A, and Model B from the dropdowns.
5. **Run Ensemble:** Leave the objective blank for a dynamic test, or enter a specific coding problem, and hit "Run Ensemble"!

## 🤝 Contributing

Contributions make the open-source community an amazing place to learn, inspire, and create. Any contributions you make are greatly appreciated.

1. Fork the Project
2. Create your Feature Branch (`git checkout -b feature/AmazingFeature`)
3. Commit your Changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the Branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📄 License

Distributed under the MIT License. See `LICENSE` for more information.

## 📬 Contact

Don Cuddihee - [@DonCudd3](https://twitter.com/DonCudd3) - doncudd3@gmail.com
Project Link: [https://github.com/Zaptrix/llm-ensemble](https://github.com/Zaptrix/llm-ensemble)
