# TechFest 2026 · IIT Bombay · AI Engineering Workshop 🛠️

**Build RAG, MCP and your first AI agent from scratch, with zero dependencies.**

A hands-on workshop by **Vinayak Gavariya** ([@vinayakgavariya](https://github.com/vinayakgavariya)).

No frameworks, no `pip install`, no magic. Just Python's standard library and
starter files with `# TODO`s that you fill in yourself. By the end you'll
understand what LangChain, vector databases, MCP SDKs and agent frameworks are
actually doing under the hood.

---

## 🗺️ The three parts

| | Project | You'll build | Time |
|---|---|---|---|
| **1** | [🔎 **RAG from Scratch**](01-rag-from-scratch) | A chatbot that answers questions about private documents: chunking, TF-IDF embeddings, cosine similarity, a vector store, prompt augmentation, an LLM call over raw HTTP, and (optionally) PDF support. | ~35 min |
| **2** | [🔌 **MCP from Scratch**](02-mcp-from-scratch) | A Model Context Protocol server speaking raw JSON-RPC over stdio, a client to talk to it, and a hookup to Claude / Cursor / VS Code. | ~35 min |
| **3** | [🤖 **Your First Agent**](03-first-agent-from-scratch) | An agent that uses tools: chat memory, tool calling, the agent loop, tools discovered over **your MCP server**, and **your RAG** as a search tool. | ~35 min |

The parts build on each other. Part 3 brings Part 1 and Part 2 together:

```
   Part 1: RAG ─────────┐
   (knowledge)          ├──►  Part 3: Agent  (LLM + tools + loop)
   Part 2: MCP ─────────┘
   (tools)
```

## 🧑‍💻 How each part works

0. Do **[Step 0: Setup](SETUP.md)** once.
1. Open the part's **README**: one concept per step, with diagrams.
2. Open the **starter file** (`rag.py`, `server.py` / `client.py`, `agent.py`). It runs from the start; the important parts are `# TODO`. Each function you write starts with a *skip-ahead* line that runs the finished version, so you delete it when you start that step.
3. Fill in a step's TODOs, run `python3 <file> <step>`, and compare with the expected output in the guide.
4. Stuck? Every step has a hidden **💡 Show solution**.
5. Fell behind? Just move on to the next step: the skip-ahead lines fill in anything you skipped.

## ✅ Prerequisites

- **Python 3.8+** (check with `python3 --version`)
- **git** to download the code (check with `git --version`), or use GitHub's **Download ZIP**
- A code editor (VS Code, PyCharm, vim, anything)
- A terminal
- **No Python and can't install it?** Use GitHub Codespaces in your browser instead (see [SETUP.md](SETUP.md#option-b-no-install-github-codespaces))
- *Optional:* an LLM API key (e.g. [Sarvam AI](https://indus.sarvam.ai/key-management)) **or** [Ollama](https://ollama.com) running locally. Every part also has an **offline mode**, so a bad WiFi day won't stop you.
- *Optional:* Claude Desktop, Claude Code, Cursor or VS Code for the last step of Part 2.

[SETUP.md](SETUP.md) shows how to install each of these. That's it. **Nothing to `pip install`.** (The one exception is the optional
PDF step at the end of Part 1, which uses `pip install pypdf`.)

## 🚀 Get started

**New to this? Start with [🧰 Step 0: Setup](SETUP.md).** It walks you through
installing Python and git, downloading this repo, and checking that it runs, on
macOS, Windows and Linux (~10 min, best done before the workshop).

**Can't install Python?** Run the whole workshop in your browser instead, free
with a GitHub account ([details](SETUP.md#option-b-no-install-github-codespaces)):

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/vinayakgavariya/techfest-2026-iitb-workshop?quickstart=1)

Already have Python 3.8+ and git? Then it's just:

```bash
git clone https://github.com/vinayakgavariya/techfest-2026-iitb-workshop.git
cd techfest-2026-iitb-workshop/01-rag-from-scratch
python3 rag.py 1
```

Then follow **[Part 1: RAG from Scratch →](01-rag-from-scratch)**

## 📁 Repository layout

```
techfest-2026-iitb-workshop/
├── SETUP.md               ← 🧰 start here: install, clone, check it runs
├── .devcontainer/         ← config for GitHub Codespaces (no-install option)
├── 01-rag-from-scratch/
│   ├── README.md          ← the step-by-step guide
│   ├── rag.py             ← ✏️ your starter file (fill in the TODOs)
│   ├── data/              ← handbook of "Pixel Chai Labs" (fictional startup): 4 .txt + 1 .pdf
│   └── checkpoints/       ← rag.py completed up to each step (step1 … step5, + step6 PDFs)
├── 02-mcp-from-scratch/
│   ├── README.md
│   ├── server.py          ← ✏️ your MCP server
│   ├── client.py          ← ✏️ your MCP client (step 5)
│   └── checkpoints/       ← step1_ping … step4_tools_call (full server), step5_client
├── 03-first-agent-from-scratch/
│   ├── README.md
│   ├── agent.py           ← ✏️ your agent
│   └── checkpoints/       ← step1_chat … step5_rag_tool
└── handouts/              ← setup + all three guides as printable PDFs
```

> 🖨️ **Prefer paper or a tablet?** Grab the PDF versions of the guides from [`handouts/`](handouts).

## 🙋 About the instructor

**Vinayak Gavariya**: [GitHub @vinayakgavariya](https://github.com/vinayakgavariya)

If this helped you, ⭐ star the repo and share what you built!

## 📄 License

[MIT](LICENSE) © 2026 Vinayak Gavariya. Use it, fork it, teach with it.
