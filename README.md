# BitToAgent
An open-source, hands-on Agentic AI learning and development framework for system software, embedded and semiconductor engineers, covering local LLMs, RAG, MCP, LangChain, LangGraph, agent harnesses, security, guardrails, evaluations and observability through practical projects.

## Project status

The application includes a command-line chat client and a local document question-answering workflow. Chat supports Ollama, OpenAI, Anthropic, and compatible APIs; document RAG currently uses Ollama. Optional local tools, an MCP server, and an agent workflow demonstrate fictional UART fixtures.

## Quick start

This example runs a local chat with Ollama. You need Git, Python 3.11 or newer, and [Ollama](https://ollama.com/download) installed. Start the Ollama application or service before running the model commands. Python 3.12 was used to test the RAG dependencies.

1. Clone the repository and create a virtual environment:

   ```sh
   git clone https://github.com/rameezrz25/BitToAgent.git
   cd BitToAgent
   python3 -m venv .venv
   ```

2. Activate the environment. On macOS or Linux run `source .venv/bin/activate`; on Windows PowerShell run `.venv\Scripts\Activate.ps1` (or `.venv\Scripts\activate.bat` in Command Prompt). On Windows, use `py` in place of `python3` when creating the environment.

3. Install the application and check the command:

   ```sh
   python -m pip install -e .
   bittoagent hello
   ```

   The last command prints `Hello from BitToAgent!` and does not require a model.

4. Download a model and ask a question:

   ```sh
   ollama pull llama3.2:latest
   bittoagent chat --model llama3.2:latest "What is a race condition?"
   ```

   Omit the question for interactive chat; enter `/quit` or `/exit` to leave. Model downloads require an internet connection and disk space.

To ask questions about your own files, follow [Ask questions about your documents](#ask-questions-about-your-documents). For hosted model APIs, see [OpenAI](#openai-provider-optional) or [Claude and other providers](#claude-and-other-providers). Run `bittoagent --help` or `bittoagent <command> --help` to see available options.

## Chat with BitToAgent

After installing the project and starting Ollama, ask a single question:

```sh
bittoagent chat "Reply with the single word READY."
```

Actual local run with `llama3.2:latest`:

```text
$ bittoagent chat "Reply with the single word READY."
READY
```

Responses may vary. Run `bittoagent chat` without a question for interactive chat; enter `/quit` or `/exit` to leave, or use Ctrl-D (Ctrl-Z then Enter on Windows). Up to ten completed turns are kept in memory for the session, plus the current question. History is discarded on exit and is bounded by turn count, not token count.

Use `bittoagent chat --model MODEL --endpoint URL --timeout SECONDS "question"` to configure the model, Ollama server (default `http://127.0.0.1:11434`), and request timeout (default 60 seconds). Prompts and history are sent to the configured endpoint, so use a server you trust. If the server is unavailable, start Ollama; if the model is missing, use `ollama list` and pull the desired model. Increase the timeout if model loading is slow.

Use `--context-budget` to limit an approximate context size (default 32000 UTF-8 bytes). Use `--show-context-estimate` to print the byte-based token proxy on stderr. This is not a model tokenizer and does not include message overhead; it may underestimate actual token use. The CLI discards the oldest complete turns first and rejects a system prompt and question that together exceed this budget.

Use `--system "Your instruction"` to send a system instruction separately from user input. For Ollama, `--temperature 0.5` and `--max-output-tokens 256` configure inference, while `--stream` prints response fragments as they arrive. Streaming, temperature, and output limits currently apply only to the direct Ollama adapter; Ctrl-C cancels a streaming request. Other providers reject these options rather than silently ignoring them.

For an optional LangChain Ollama implementation of the same chat interface, install `python -m pip install -e ".[langchain]"` and use `bittoagent chat --provider langchain-ollama "Hello"`. This requires a running Ollama server. The integration is optional; its dependencies are not required for the other providers.

For Python integrations, `bittoagent.model.ModelClient` defines the text chat contract and `FakeModel` records calls without a server. `bittoagent.prompts.messages_for` separates system and user messages. `bittoagent.structured.parse_structured` validates JSON text against a caller-supplied Pydantic model and raises `ModelError` on invalid output; callers must instruct the model to return the desired schema. Parsing does not guarantee the factual accuracy of model output.

### OpenAI provider (optional)

To use a hosted OpenAI model, obtain an API key from the OpenAI platform and set `OPENAI_API_KEY` in your environment. For example, use `export OPENAI_API_KEY='your-key'` on macOS or Linux, or `$env:OPENAI_API_KEY='your-key'` in PowerShell. Keep keys out of files, commits, and shared terminal history; use your system's secure environment or secret manager when possible.

Choose a model available to your API account and run:

```sh
bittoagent chat --provider openai --model YOUR_MODEL "Hello"
```

Omit the question for interactive mode. Requests send the prompt and session history to OpenAI and may incur usage charges; see [OpenAI API pricing](https://platform.openai.com/pricing/). This integration uses the Responses API with `store: false`, supports text responses only, and requires a network connection. The OpenAI endpoint is fixed. The API key is read from the environment and is not written to project files. Errors report the HTTP status without printing provider response bodies or credentials. Check the key, model access, and usage limits if authentication or a request fails. See the [OpenAI API documentation](https://platform.openai.com/docs/) for account setup and model availability.

### Claude and other providers

For Claude, set `ANTHROPIC_API_KEY` securely in your environment and select a model available to your account:

```sh
bittoagent chat --provider anthropic --model YOUR_CLAUDE_MODEL "Hello"
```

For APIs supporting the OpenAI-compatible **Chat Completions** format, select the base URL, model, and the name of the environment variable holding that provider's key. Set the key outside the command, for example with your system's secret manager; `--api-key-env` takes the variable's name, not the key itself.

```sh
# Grok via xAI
bittoagent chat --provider compatible --endpoint https://api.x.ai/v1 --model YOUR_GROK_MODEL --api-key-env XAI_API_KEY "Hello"

# Hugging Face Inference Providers
bittoagent chat --provider compatible --endpoint https://router.huggingface.co/v1 --model YOUR_HF_MODEL --api-key-env HF_TOKEN "Hello"

# An OpenCode Zen model that supports Chat Completions
bittoagent chat --provider compatible --endpoint https://opencode.ai/zen/v1 --model YOUR_ZEN_MODEL --api-key-env OPENCODE_API_KEY "Hello"
```

For another compatible service, replace the endpoint, model, and environment variable name. If omitted, the key variable defaults to `BTA_API_KEY`. For an endpoint that requires no key, explicitly use `--no-api-key` instead. Remote compatible endpoints require HTTPS; HTTP is allowed only for localhost or loopback. Always verify the endpoint before sending it a key or conversation. Authentication headers are not forwarded on redirects. A custom endpoint is supported for `compatible` and Ollama only; the OpenAI and Anthropic integrations use their official endpoints.

Provider APIs, available models, quotas, and prices differ and can change. Open-weight models are not necessarily free to run through a hosted service; check the provider's current terms and billing before use. OpenCode Zen models can use different API formats, so only its Chat Completions-compatible models work with this adapter. Cursor is an editor, not a generic model endpoint in this integration; use a provider's documented compatible API rather than assuming an editor subscription supplies API access. This integration supports text chat only, not streaming, tools, images, or arbitrary provider-specific API formats. See [Anthropic's API](https://platform.claude.com/docs/en/api/messages/create), [xAI's API](https://docs.x.ai/developers/model-capabilities/legacy/chat-completions), [Hugging Face Inference Providers](https://huggingface.co/docs/inference-providers/index), and [OpenCode Zen](https://opencode.ai/docs/zen/) for current details.

## Ask questions about your documents

Install the local RAG and PDF extras with a compatible Python environment, start Ollama, and install an embedding model and a chat model. For example:

```sh
python -m pip install -e ".[rag,pdf]"
ollama pull all-minilm
ollama pull llama3.2:latest

bittoagent ingest "path/to/manual.pdf" --index .bittoagent/manual-index --embedding-model all-minilm
bittoagent ask "What does the manual say about startup?" --index .bittoagent/manual-index --embedding-model all-minilm --model llama3.2:latest
```

`ingest` accepts one or more local PDF, `.md`, `.txt`, or `.c` files. The index stores text, vectors, source IDs, and file paths locally. IDs are generated from each file's path unless `--source-id` is specified for a single file; moving a file changes its automatic ID. Existing source IDs are rejected rather than silently replacing data: use a new index or a different ID for an updated document. Use the same embedding model for ingestion and queries. Models and dependencies must be downloaded separately; an embedding model can reject chunks exceeding its context window, in which case reduce `--chunk-size` and `--overlap`. Chroma also limits the number of chunks per ingestion; very large inputs may need to be split into smaller files or batches.

The default PDF path extracts embedded text. For scanned pages, install `python -m pip install -e ".[ocr]"` and add `--ocr` to `ingest`; OCR normally runs only on pages without embedded text. Use `--ocr-all` for mixed-content pages: it appends OCR to embedded text and may duplicate content. OCR can be inaccurate, and blank or unreadable pages are reported. For a password-protected PDF, put its password in an environment variable and provide the variable name with `--pdf-password-env VARIABLE_NAME`; do not put passwords in command arguments or committed files. Malformed PDFs, unsupported encryption, poor scans, or unsupported OCR languages can still fail. Only index documents you are authorized to use, and treat PDFs as untrusted input.

For C functions, install `python -m pip install -e ".[code]"`; each parsed function retains its file and line metadata. The parser handles C, not C++, and rejects syntax errors or unsupported preprocessing. Chroma and OCR have native dependencies; Python 3.12 was used for local testing, while installation failed on Python 3.15 due to an unavailable `onnxruntime` distribution.

`ask` accepts `--retrieval semantic`, `keyword`, or `hybrid`; the optional `--rerank` applies a simple lexical reranker. Keyword search reads the stored chunks into memory and matches ASCII words and identifiers; it is a small-corpus baseline, not a scalable or multilingual full-text engine. `--langchain` uses the optional adapter after installing `.[langchain]`. The [reranking fixture comparison](docs/reranking-baseline.md) is a small reproducible example, not evidence of general improvement.

Retrieved document text and questions are presented to the model as untrusted data, but prompting alone cannot prevent prompt injection. Returned citations are checked against retrieved source IDs and locations; this does not prove an answer is correct or supported by the cited passage. Review answers and sources before relying on them. The local index can contain sensitive document text and paths; keep it private. If you configure a nonlocal Ollama endpoint, your documents and questions are sent to that server.

## Local model smoke test

Ollama runs models locally. Install it for your operating system from [ollama.com/download](https://ollama.com/download) and start the Ollama application or service. In a terminal, download a small model and run a prompt:

```sh
ollama pull llama3.2:latest
ollama run llama3.2:latest "Reply with the single word READY."
```

The first command downloads model data and requires network access and available disk space. The second should return text; model output can vary. Run `ollama list` to see installed models, and replace `llama3.2:latest` with another installed model if needed.

If the command cannot connect, make sure the Ollama application or service is running. If the model does not fit your machine, choose a smaller compatible model. Consult the Ollama documentation for platform-specific setup.

## Tools and MCP

The examples use a **fictional** UART STATUS register: bit 0 is `RX_READY` and bit 1 is `OVERRUN`. The tools are independent of chat and RAG; they are never executed automatically by those commands.

### Use local tools

The registry validates arguments and results, rejects unknown names, and exposes only explicitly registered tools. From the activated environment:

```sh
python - <<'PYCODE'
from bittoagent.tools import default_registry

registry = default_registry()
print(registry.invoke("decode_register", {"value": 3}))
print(registry.invoke("parse_uart_log", {"text": "[ERROR] UART: overrun"}))
PYCODE
```

The log parser accepts one event per line in `[INFO] UART: message`, `[WARN] UART: message`, or `[ERROR] UART: message` format. The programmatic `read_workspace_file` helper requires an explicit relative-path allowlist and size limit; it rejects symlinks. It is intended for a trusted local workspace, not as a sandbox against concurrent filesystem changes.

For model-generated calls, `run_model_tool_call(model, prompt, registry)` asks a configured `ModelClient` for one JSON call and validates it before executing an approved tool. Callers opt in explicitly; this is a basic structured-output example, not provider-native function calling or an autonomous agent. Model output can still select any registered tool, so only register tools you are willing to run.

### Run the MCP server

Install the optional SDK and start the server explicitly using stdio:

```sh
python -m pip install -e ".[mcp]"
python -m bittoagent.mcp_server
```

The server speaks MCP over standard input/output and waits for a client; it is not an interactive terminal. Stop it with Ctrl-C. Configure an MCP-compatible client to start the same command using its activated Python interpreter. The server exposes `decode_register_tool`, `parse_uart_log_tool`, the fixed resource `bittoagent://fixtures/uart-status`, and the `uart_diagnostic` prompt. The resource is fixed text; arbitrary file access is not exposed. Fetching the prompt does not execute tools.

### Call a reviewed MCP tool from Python

A stdio server is a local program and starting it executes that program. Review its executable, arguments, environment, and tool schemas before trusting it. The following example pins the current sample server's input and output schema digest. If the SDK or schema changes, inspect the new schema and update the pin only after review; do not automatically trust values supplied by an unknown server.

```python
import asyncio
import sys
from bittoagent.mcp_client import TrustedMCPClient, TrustedServer

server = TrustedServer(
    command=sys.executable,
    args=("-m", "bittoagent.mcp_server"),
    tools={"decode_register_tool": "64071f03d56134b42132542b4decee6af03e6822397c930ca5571908a1a23fda"},
)
client = TrustedMCPClient({"local-uart": server}, "local-uart")
print(asyncio.run(client.call("decode_register_tool", {"value": 3})))
```

The client checks the approved tool and schema before each call and rejects error or invalid structured results. A schema pin does not verify the executable or its behavior, sandbox it, or prevent a trusted server from changing its behavior. Keep configuration under your control and run only servers you trust. The server and client require the optional MCP dependency; the rest of the application does not.

Run the local and MCP checks with `python -m pip install -e ".[dev,mcp]"` followed by `python -m pytest tests/test_tools_mcp.py`. These tests start a local subprocess but need no model or network after installation.

## Agentic workflow

The optional LangGraph example diagnoses a **fictional** UART clock-disabled scenario. It demonstrates planning, retrieval, tool use, bounded execution, evidence checks, and a separate human approval step. It does not connect to hardware or make hardware writes.

Install and run a deterministic offline example from the repository root:

```sh
python -m pip install -e ".[agent]"
python - <<'PYCODE'
import json
from bittoagent.firmware_workflow import CLOCK_SOURCE, DOC_SOURCE, run_firmware_workflow
from bittoagent.tools import default_registry

class ExampleModel:
    def __init__(self):
        self.steps = iter([
            {"action": "retrieve"},
            {"action": "tool", "name": "decode_register", "arguments": {"value": 0}},
            {"action": "final", "citations": [CLOCK_SOURCE, DOC_SOURCE]},
        ])

    def chat(self, messages):
        return json.dumps(next(self.steps))

result = run_firmware_workflow(ExampleModel(), "Why is the synthetic UART silent?", default_registry())
print(result["status"], result["report"])
print("Sources:", result["citations"])
PYCODE
```

The graph calls the supplied model through the existing `ModelClient.chat` interface. It expects a JSON action rather than provider-native tool calls; model behavior varies, and invalid plans stop the workflow. The default retrieval function supplies two synthetic fixture facts; callers can inject another retriever, but the built-in verifier only recognizes the exact UART clock fixture and its two source IDs. Missing or mismatched evidence produces an uncertain report. This narrow check is not a general factuality or source-trust verifier.

```mermaid
flowchart TB
    REQUEST["Question"] --> PLAN["Planner with step limits"]
    PLAN -->|"Retrieve"| RETRIEVE["Retrieve evidence; bounded transient retries"]
    PLAN -->|"Tool"| TOOL["Validate and run registered tool"]
    RETRIEVE --> PLAN
    TOOL --> PLAN
    PLAN -->|"Final"| VERIFY["Verify fixture evidence and citations"]
    VERIFY --> REPORT["Diagnosis or uncertainty"]
    PLAN -->|"Simulated write"| APPROVAL["Pause for explicit approval"]
    APPROVAL --> SIMULATE["Simulate only after approval"]
```

For a proposed simulated write, create a `SimulationApproval` and pass it as `approval=gate` to `run_firmware_workflow`. If the result has `status == "approval_required"`, present its `approval_request` to a person. After their decision, call `resume_simulation(gate, result["approval_request"], approved=True)` or pass `approved=False` to deny. Approval applies once to the exact `UART_CLOCK` arguments, and the result is only a simulation. Approval records live in memory and are lost on restart; they are not user authentication or a durable approval system. A changed request requires new approval.

```python
from bittoagent.approval import SimulationApproval
from bittoagent.firmware_workflow import resume_simulation

gate = SimulationApproval()
# Pass approval=gate when running the workflow. If it pauses, show the
# approval_request to a person and use their explicit decision here:
# outcome = resume_simulation(gate, result["approval_request"], approved=True)
```

The plain Python `run_agent` example supports bounded tool calls without LangGraph. Both workflows execute only when explicitly invoked; register only trusted, read-only tools, since the registry itself does not classify side effects. A malicious model or untrusted retrieved text can still influence its choices. The approval gate applies only to the fixed simulated-write action, not arbitrary tools. Model calls and retrievers supplied by callers may use external services, according to their own configuration.

Run `python -m pip install -e ".[dev,agent]"` and `python -m pytest tests/test_agent_workflow.py` to test the agent examples without a model or network after installation. The manual milestone workflow also installs the agent extra.

## RAG data flow

Retrieval-augmented generation (RAG) first indexes documents, then searches them for evidence when a question is asked. These are separate operations: index a file once, then ask multiple questions.

### 1. Ingest documents

```mermaid
flowchart TB
        FILES["PDF, Markdown, text, or C files"] --> TYPE{"File type"}
        TYPE -->|"PDF"| PDF["Extract pages; optional password and OCR"]
        TYPE -->|"Text / Markdown"| TEXT["Read UTF-8 text"]
        TYPE -->|"C"| CODE["Extract functions and line ranges"]
        PDF --> CHUNK["Split into character chunks"]
        TEXT --> CHUNK
        CHUNK --> EMBED["Generate document embeddings"]
        CODE --> EMBED
        EMBED --> INDEX[("Chroma index\ntext + vectors + source metadata")]
    classDef input fill:#e8f1ff,stroke:#2563eb,color:#172554
    classDef store fill:#ecfdf5,stroke:#059669,color:#064e3b
    class FILES input
    class INDEX store
```

### 2. Ask questions

The question-answering flow reads the index created during ingestion.

```mermaid
flowchart TB
        INDEX[("Chroma index")]
        QUESTION["User question"] --> MODE{"Retrieval mode"}
        MODE -->|"Semantic / hybrid"| SEM["Embed question; rank by similarity"]
        MODE -->|"Keyword / hybrid"| KEY["Match terms and identifiers"]
        SEM --> RANK["Fuse hybrid results; optionally rerank"]
        KEY --> RANK
        RANK --> FOUND{"Evidence found?"}
        FOUND -->|"No"| NOEVIDENCE["Report missing evidence"]
        FOUND -->|"Yes"| PROMPT["Send question and evidence to model"]
        PROMPT --> CHECK{"Citations match retrieved sources?"}
        CHECK -->|"Yes"| ANSWER["Return answer and source locations"]
        CHECK -->|"No"| INVALID["Report unverifiable answer"]
    INDEX --> SEM
    INDEX --> KEY
    classDef input fill:#e8f1ff,stroke:#2563eb,color:#172554
    classDef store fill:#ecfdf5,stroke:#059669,color:#064e3b
    classDef result fill:#fff7ed,stroke:#d97706,color:#78350f
    class QUESTION input
    class INDEX store
    class ANSWER,NOEVIDENCE,INVALID result
```

## System architecture

### Document question answering

```mermaid
flowchart TB
    USER["Developer"] --> CLI
    FILES["User-selected local files"] --> LOAD

    subgraph APP["BitToAgent Python application"]
        direction TB
        CLI["Command-line interface"]
        LOAD["Loaders and chunking"]
        OCR["Optional PDF OCR"]
        CPARSER["Optional C function parser"]
        RETRIEVE["Semantic, keyword, hybrid and reranking"]
        ANSWER["Prompt construction and citation validation"]
        LC["Optional LangChain adapter"]
        CLI --> LOAD
        CLI --> RETRIEVE
        LOAD -.-> OCR
        LOAD -.-> CPARSER
        RETRIEVE --> ANSWER
        CLI -.->|"Optional"| LC
        LC -.-> RETRIEVE
        LC -.-> ANSWER
    end

    subgraph DATA["Local storage"]
        INDEX[("Chroma: chunks, vectors, source IDs, paths and locations")]
    end

    subgraph MODELS["Ollama endpoint — local by default"]
        EMB["Embedding model"]
        LLM["Chat model"]
    end

    LOAD -->|"Chunk text"| EMB
    EMB -->|"Document vectors"| INDEX
    LOAD -->|"Text and metadata"| INDEX
    RETRIEVE -->|"Query for semantic search"| EMB
    EMB -->|"Query vector"| RETRIEVE
    INDEX -->|"Candidate chunks"| RETRIEVE
    ANSWER <-->|"Evidence and model response"| LLM

    classDef app fill:#e8f1ff,stroke:#2563eb,color:#172554
    classDef store fill:#ecfdf5,stroke:#059669,color:#064e3b
    classDef service fill:#fff7ed,stroke:#d97706,color:#78350f
    class CLI,LOAD,OCR,CPARSER,RETRIEVE,ANSWER,LC app
    class INDEX store
    class EMB,LLM service
```

### Direct chat

```mermaid
flowchart TB
    USER["Developer"] --> CLI["Command-line interface"]
    CLI --> CHAT["Direct chat"]
    CHAT <--> OLLAMA["Ollama endpoint — local by default"]
    CHAT <--> HOSTED["Optional hosted chat APIs"]

    classDef app fill:#e8f1ff,stroke:#2563eb,color:#172554
    classDef service fill:#fff7ed,stroke:#d97706,color:#78350f
    class CLI,CHAT app
    class OLLAMA,HOSTED service
```

The RAG path uses Ollama and a persistent local Chroma index; direct chat can also use hosted providers. A configured remote Ollama endpoint receives the supplied text and questions. The local index contains extracted text and source paths, so keep it private. Citations are checked against retrieved source locations, not verified for factual support; treating retrieved text as untrusted does not guarantee protection against prompt injection.

## Systems Debugging RAG corpus

The initial [synthetic corpus](corpus/systems-debugging/) is a small set of traceable teaching fixtures for memory, concurrency, Linux crashes, and a fictional UART register. Its [manifest](corpus/systems-debugging/manifest.json) records source IDs, known facts, example questions, provenance, and license. Run `python -m pytest tests/test_corpus.py` to check the corpus without a model or network.

The broader domain roadmap includes C and C++ lifetimes and memory; processes, scheduling, and virtual memory; synchronization and thread safety; Linux crashes and debugging; CPU, memory, and cache performance; and interrupts, RTOS tasks, and embedded constraints. The initial examples do not cover the whole roadmap and should not be used as production diagnostic guidance.

For programmatic ingestion, `bittoagent.documents.load_text(path, source_id=...)` reads one UTF-8 `.md` or `.txt` file and returns its text, source ID, and path. Install `python -m pip install -e ".[pdf]"` to use `load_pdf(path, source_id=...)`, which returns a document per page with one-based page numbers. The caller provides the ID and chooses the file; these loaders do not enforce a workspace sandbox or scan directories.

`bittoagent.chunking.chunk_document` splits a document into fixed-size character chunks with configurable overlap. Each chunk retains its source ID, path, optional page, and character offsets. This simple baseline is not token-aware and may split sentences or code.

`bittoagent.embeddings.OllamaEmbeddings` converts a list of texts into local vectors using an explicitly selected Ollama embedding model. Install that model separately and keep the model consistent for documents and queries. The adapter validates vector counts and dimensions and requests errors instead of silently truncating oversized inputs.

`bittoagent.search.InMemoryIndex` ranks supplied chunk vectors using cosine similarity. The caller supplies embeddings for both chunks and queries and must use the same model for each. The index is held only in memory and has no persistence or model identity checks; it is a baseline for later work.

## Development and testing

Python 3.11 or newer and pip are required. Open the repository root in any editor or terminal and check your Python version first:

```sh
python3 --version
```

On Windows, use `py --version` instead. If the displayed version is older than 3.11, install a supported Python version and select its executable explicitly. For example, use `python3.12` on macOS or Linux if Python 3.12 is installed, or `py -3.12` on Windows. Replace these examples with the supported version installed on your system.

Create a virtual environment with the supported interpreter. For example, if `python3 --version` reports 3.11 or newer:

```sh
python3 -m venv .venv
```

If `python3` is too old, use `python3.12 -m venv .venv` instead, substituting your installed version. On Windows, for example, use `py -3.12 -m venv .venv`.

Activate it using `source .venv/bin/activate` on macOS or Linux, or `.venv\Scripts\activate` in Windows Command Prompt (`.venv\Scripts\Activate.ps1` in PowerShell). Install the package and its pinned direct development dependencies:

```sh
python -m pip install -e ".[dev]"
python -c "import bittoagent; print(bittoagent.__file__)"
```

If editable installation fails with an outdated pip, run `python -m pip install --upgrade pip` in the activated environment and retry. Upgrading pip requires network access.

The displayed path should point to `src/bittoagent`. Editable installation uses the source files directly, so changes are available without reinstalling. The pytest version is pinned; transitive and build dependencies are not locked.

Run the CLI and tests from the activated environment:

```sh
bittoagent hello
python -m pytest
```

The command prints `Hello from BitToAgent!`. It uses Python's standard `argparse` module and does not need a model. The tests run without network access after installation; GitHub Actions downloads Python and dependencies during setup.

To optionally validate a completed milestone on GitHub, open **Actions → Milestone validation → Run workflow**, select the branch and enter the milestone name. The workflow runs only when started manually; the milestone name is a label for the run and does not verify milestone completion. Run tests locally for ongoing changes. The workflow must be present on the default branch before GitHub offers the manual run button.

## Contribution naming

Use a ticket ID and a short action for commit subjects and pull request titles, for example `BTA-137: Clarify Python setup`. For multiple tickets, use `BTA-006, BTA-007: Add local chat`. Use the GitHub issue number in the pull request description, such as `Closes #142`. Git-generated merge and revert messages may use their default format.

A lightweight GitHub Actions check validates pull request titles when a PR is opened, reopened, or edited. It checks the format, not whether the ticket exists or the action accurately describes the changes. Commit subjects are a contributor convention and are not automatically checked. The milestone test workflow remains manual.

## IDE workflow

The terminal commands work in any IDE. In VS Code, install the Python and Python Debugger extensions, select the virtual environment as the Python interpreter, then run the **BitToAgent: interactive chat** task or start the matching debug configuration. Both use the integrated terminal; Ollama must already be running.

## Repository structure

```text
BitToAgent/
├── AGENTS.md              # Guidance for contributors and coding agents
├── LICENSE                # Apache License 2.0
├── README.md
├── pyproject.toml         # Package and development dependencies
└── src/
    └── bittoagent/        # Python package
```

## License

Distributed under the Apache License 2.0; see [LICENSE](LICENSE).

For development and pull request guidance, see [CONTRIBUTING.md](CONTRIBUTING.md). For release preparation, see [RELEASE.md](RELEASE.md). To report a vulnerability, see [SECURITY.md](SECURITY.md).
