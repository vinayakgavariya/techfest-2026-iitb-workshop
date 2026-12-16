# Part 3: Your First AI Agent from Scratch 🤖

> **TechFest 2026 · IIT Bombay** · Workshop by [Vinayak Gavariya](https://github.com/vinayakgavariya)
>
> ⏱️ ~35 minutes · 🐍 Python 3.8+ · 📦 **zero pip installs**

A chatbot *talks*. An **agent** *does things*: it decides which tools to use,
uses them, looks at the results, and keeps going until the job is done. You'll
build one from an empty loop, then hand it the MCP server from Part 2 and the
RAG search from Part 1 as tools.

---

## What is an agent?

```
                 an agent = an LLM + tools + a loop

   You ──► "What's (12 × 7) + 5, and what's on Wednesday's lunch menu?"
             │
             ▼
     ┌────────────────┐  "I need calculate()       ┌──────────────────┐
     │      LLM       │ ─ and search_handbook()" ─► │   your Python    │
     │   (thinks)     │                             │   runs the tools │
     │                │ ◄──── tool results ──────── │   (acts)         │
     └───────┬────────┘                             └──────────────────┘
             │  repeat until the LLM stops asking for tools
             ▼
   "89. And Wednesday lunch is masala dosa with filter coffee!"
```

The key idea is **tool calling**. You send the LLM a list of tools (name,
description, JSON Schema, the same "menu" as MCP!). Instead of answering, the
LLM can reply with *"please call `calculate` with `{"expression": "12*7+5"}`"*.
**Your code** runs the function and sends the result back. The LLM never runs
anything itself.

```
messages = [
  {"role": "system",    "content": "You are a helpful assistant..."},
  {"role": "user",      "content": "What is (12 * 7) + 5?"},
  {"role": "assistant", "tool_calls": [{"id": "call_1", "function": {"name": "calculate", ...}}]},
  {"role": "tool",      "tool_call_id": "call_1", "content": "89"},
  {"role": "assistant", "content": "(12 × 7) + 5 = 89"}
]
```

That list *is* the agent's memory. Everything you build today manages it.

---

## How this workshop works

> 🧰 **First time here?** Do **[Step 0: Setup](../SETUP.md)** first: install Python and git, download the code, and check it runs (~10 min).

Then, from the `techfest-2026-iitb-workshop` folder:

```bash
cd 03-first-agent-from-scratch
python3 agent.py 1
```

Open **[`agent.py`](agent.py)**. The boring parts (the HTTP call to the LLM,
the tool functions, the chat prompt) are written. The agent parts are `# TODO`.
For each step: read, delete the skip-ahead line(s), fill in the TODOs, run `python3 agent.py <step>`, and use
**Show solution** if you're stuck.

### ⏭️ The skip-ahead lines

Every function you'll write starts with one line marked `# <- skip-ahead`, like this:

```python
def run_agent(messages, max_steps=5):
    return finished("run_agent", step=3)(messages, max_steps)  # <- skip-ahead: delete this line when you start TODO 3
```

That line runs the **finished** version from `checkpoints/step5_rag_tool.py`. So `agent.py`
works from the very first minute, every command in this guide gives the right
output, and if you skip a step, the later steps still work.

- ✏️ **Starting a TODO? Delete its skip-ahead line first.** From then on, *your* code runs.
- 👀 While a step still uses the finished version, you'll see a reminder like
  `[skip-ahead] step 2 isn't written yet ...` in the output.
- 🆘 **Fell behind?** Just move on to the next step. The skip-ahead lines cover what you missed.

### Pick an LLM

The same setup as Part 1. The LLM must support **tool calling**: Sarvam's
`sarvam-105b`, Ollama's `llama3.2` and most hosted models do.

| Option | What to do |
|---|---|
| **Sarvam AI** | Get a key at [indus.sarvam.ai/key-management](https://indus.sarvam.ai/key-management), then `export SARVAM_API_KEY=your_key` |
| **Ollama** (local, free) | `ollama pull llama3.2`, then `export LLM_BASE_URL=http://localhost:11434/v1` |
| **Any OpenAI-compatible API** | `export LLM_BASE_URL=https://.../v1 LLM_API_KEY=... LLM_MODEL=...` |
| **No key, no internet** | Offline practice mode: a pretend LLM picks tools with keyword rules. Good enough to test your loop! |

---

## Step 1: A chatbot with memory (5 min)

LLM APIs are **stateless**: they remember nothing between calls. A chatbot
"remembers" because we send the *entire* conversation every time. `call_llm()`
(already written) sends the `messages` list and returns the assistant's reply
as a dict.

**📝 Your task:** fill in `TODO 1` in `chat()`: add the user's message, call
the LLM, and add its reply to the history.

```bash
python3 agent.py 1
```

```
You: Hi! My name is Asha.
Agent: Hi Asha! How can I help you today?

You: What's my name?
Agent: Your name is Asha.            ← memory works!
```

(That's with a real LLM. In offline mode the pretend LLM just says hi, but you can still check that your code runs.)

<details>
<summary>💡 Show solution</summary>

```python
def chat(messages, user_text):
    """Remember what the user said, ask the LLM, remember its reply too."""
    messages.append({"role": "user", "content": user_text})
    reply = call_llm(messages)
    messages.append(reply)
    return reply["content"]
```

</details>

> 💡 **Try it:** comment out the line that appends the reply. Does it still remember?

---

## Step 2: Give it tools (7 min)

A tool has two halves:

1. a plain **Python function**: `calculate`, `get_time` and `roll_dice` are written for you
2. a **definition** the LLM reads: name, description and a JSON Schema for the arguments

When the LLM asks for a tool, we get its name and its arguments as a **JSON
string**. `run_tool()` turns that into a real function call. It must
**always return text, never crash**: errors go back to the LLM, which can
read them and try again.

**📝 Your task:** fill in `TODO 2a` (the `roll_dice` definition in `TOOLS`) and `TODO 2b` (`run_tool`).

```bash
python3 agent.py 2
```

```
Tools the LLM can see: ['calculate', 'get_time', 'roll_dice']
calculate  -> 89
get_time   -> Wednesday, 16 December 2026, 10:30 AM
roll_dice  -> 17
calculate  -> Error: only numbers and + - * / % ( ) are allowed, and no ** (powers can be huge)
fly        -> Error: unknown tool 'fly'
```

<details>
<summary>💡 Show solution</summary>

```python
# What the LLM sees: name, description and a JSON Schema for the arguments
TOOLS = [
    {"type": "function", "function": {
        "name": "calculate",
        "description": "Evaluate a maths expression. Use this for ANY arithmetic.",
        "parameters": {"type": "object",
                       "properties": {"expression": {"type": "string", "description": "e.g. (12 * 7) + 5"}},
                       "required": ["expression"]}}},
    {"type": "function", "function": {
        "name": "get_time",
        "description": "Get the current date and time.",
        "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {
        "name": "roll_dice",
        "description": "Roll a dice and return the number it lands on.",
        "parameters": {"type": "object",
                       "properties": {"sides": {"type": "integer", "description": "number of sides, default 6"}}}}},
]


def run_tool(name, arguments):
    """Run a tool the LLM asked for. Always returns text, even when things go wrong."""
    if name not in TOOL_FUNCTIONS:
        return f"Error: unknown tool '{name}'"
    try:
        if isinstance(arguments, str):  # most APIs send the arguments as a JSON string
            arguments = json.loads(arguments or "{}")
        return str(TOOL_FUNCTIONS[name](**arguments))
    except Exception as error:
        return f"Error: {error}"  # the LLM reads this and can try again
```

</details>

> 🔍 **Look closely:** compare a definition in `TOOLS` with the `inputSchema`
> in your MCP server from Part 2. Same JSON Schema! That's why MCP tools plug
> straight into agents (Step 4).

---

## Step 3: The agent loop (10 min) ⭐

This is the heart of every agent: Claude Code, Cursor and ChatGPT's agents
all run some version of this loop.

```
repeat (at most max_steps times):
    reply = LLM(messages, tools)
    if the reply has no tool calls:  return its text        ← done!
    for each tool call:
        result = run the tool
        add the result to messages (as a "tool" message)   ← observe
```

`max_steps` is a safety net: without it a confused LLM could loop forever (and burn your API credits).

**📝 Your task:** fill in `TODO 3` in `run_agent()`.

```bash
python3 agent.py 3
```

With a real LLM, try something that needs **several** tools:

```
You: Roll two dice and multiply the results.
   🔧 roll_dice({"sides": 6})
   ↳ 4
   🔧 roll_dice({"sides": 6})
   ↳ 5
   🔧 calculate({"expression": "4 * 5"})
   ↳ 20
Agent: You rolled a 4 and a 5. Multiplied together, that's 20!
```

In offline mode:

```
Step 3: an agent with tools: calculate, get_time, roll_dice
Type 'quit' to exit.

You:    🔧 calculate({"expression": "(12 * 7) + 5"})
   ↳ 89
Agent: (offline LLM) The tool said: 89 

You:
```

<details>
<summary>💡 Show solution</summary>

```python
# ---------------------------------------------------------------
# STEP 3: The agent loop - think, act, observe, repeat
# ---------------------------------------------------------------
def run_agent(messages, max_steps=5):
    """Keep calling the LLM until it answers without asking for a tool."""
    for _ in range(max_steps):
        reply = call_llm(messages, TOOLS)
        messages.append(reply)
        if not reply.get("tool_calls"):
            return reply["content"]  # no tools requested: this is the final answer

        for call in reply["tool_calls"]:
            name = call["function"]["name"]
            arguments = call["function"]["arguments"]
            print(f"   🔧 {name}({arguments})")
            result = run_tool(name, arguments)
            print(f"   ↳ {result[:200]}")
            # Tell the LLM what happened. tool_call_id links the result to the request.
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})

    return "Sorry, I gave up after too many steps."
```

</details>

> 💡 **Try it:** ask *"What is 2 ** 1000?"*. `calculate` refuses `**` with an
> error. Watch a real LLM read the error and find another way.

---

## Step 4: Plug in MCP tools from Part 2 (7 min)

Hard-coding every tool doesn't scale. With MCP, the agent **discovers**
tools at runtime: start the server, call `tools/list`, and add whatever it
offers. We reuse the `MCPClient` you wrote in Part 2 (`import_file()` loads it
by path) and the full server from Part 2's checkpoints.

Each MCP tool becomes a Python function through a small **closure**:
`make_mcp_caller(client, "save_note")` returns a function that, when called,
sends `tools/call` for `save_note` to the server.

**📝 Your task:** fill in `TODO 4a` (`make_mcp_caller`) and `TODO 4b` (the loop in `connect_mcp_tools`).

```bash
python3 agent.py 4
```

```
Step 4: tools (local + MCP): calculate, get_time, roll_dice, add, count_words, save_note, list_notes, read_note
Type 'quit' to exit.

You:    🔧 list_notes({})
   ↳ No notes yet.
Agent: (offline LLM) The tool said: No notes yet. 

You:
```

With a real LLM: *"Save a note called 'ideas' saying: build an agent for the mess menu"*,
then *"What did I write in my ideas note?"*

<details>
<summary>💡 Show solution</summary>

```python
def make_mcp_caller(client, tool_name):
    """Wrap one MCP tool as a normal Python function."""
    def call(**arguments):
        result = client.request("tools/call", {"name": tool_name, "arguments": arguments})
        return "\n".join(block["text"] for block in result["content"])
    return call


def connect_mcp_tools(server_file=MCP_SERVER_FILE):
    """Start the MCP server, ask for its tools and add them to our agent."""
    client = import_file(MCP_CLIENT_FILE).MCPClient(server_file)
    client.connect()
    for tool in client.request("tools/list")["tools"]:
        if tool["name"] in TOOL_FUNCTIONS:
            continue  # we already have a tool with this name (get_time)
        # MCP's inputSchema is exactly the JSON Schema the LLM API wants
        TOOLS.append({"type": "function", "function": {
            "name": tool["name"],
            "description": tool["description"],
            "parameters": tool["inputSchema"],
        }})
        TOOL_FUNCTIONS[tool["name"]] = make_mcp_caller(client, tool["name"])
    return client
```

</details>

> 🧠 Your agent now has 8 tools and you only wrote 3 of them. Point
> `MCP_SERVER_FILE` at **your own** `server.py` from Part 2 and add a tool
> there: the agent picks it up without changing a line of `agent.py`.

---

## Step 5: Give it knowledge, RAG as a tool (5 min)

Last piece: the RAG system from Part 1 becomes just another tool. This is
called **agentic RAG**: instead of *always* searching, the LLM decides *when*
to search (and what to search for).

`add_rag_tool()` imports your Part 1 code, builds the index and registers a
`search_handbook` tool.

**📝 Your task:** fill in `TODO 5` (`search_handbook`).

```bash
python3 agent.py      # same as: python3 agent.py 5
```

```
Step 5: tools (local + MCP + RAG): calculate, get_time, roll_dice, add, count_words, save_note, list_notes, read_note, search_handbook
Type 'quit' to exit.

You:    🔧 search_handbook({"query": "How many casual leaves do I get?"})
   ↳ [leave_policy.txt] Pixel Chai Labs - Leave Policy Every full-time employee at Pixel Chai Labs gets 24 casual leaves per calendar year. Casual leaves are cr
Agent: (offline LLM) The tool said: [leave_policy.txt] Pixel Chai Labs - Leave Policy Every full-time employee at Pixel Chai Labs gets 24 casual leaves per cale

[leave_polic 

You:
```

With a real LLM, combine everything in one question:

- *"How many casual leaves do I get per year, and how many is that per month?"* (RAG + calculator)
- *"Find the Chai Hacks prize money and save it as a note called 'goals'"* (RAG + MCP)
- *"What day is it today, and what's for lunch?"* (clock + RAG)

<details>
<summary>💡 Show solution</summary>

```python
# ---------------------------------------------------------------
# STEP 5: Give the agent knowledge - RAG as a tool (Part 1!)
# ---------------------------------------------------------------
def add_rag_tool():
    rag = import_file(RAG_FILE)
    rag.DATA_DIR = os.path.join(os.path.dirname(RAG_FILE), "..", "data")
    store = rag.build_index()

    def search_handbook(query):
        results = store.search(query, top_k=3)
        return "\n\n".join(f"[{item['source']}] {item['text']}" for score, item in results)

    TOOLS.append({"type": "function", "function": {
        "name": "search_handbook",
        "description": "Search the Pixel Chai Labs employee handbook (leave, WiFi, IT, office, "
                       "food, hackathon). Use it for ANY question about Pixel Chai Labs.",
        "parameters": {"type": "object",
                       "properties": {"query": {"type": "string"}},
                       "required": ["query"]}}})
    TOOL_FUNCTIONS["search_handbook"] = search_handbook
```

</details>

---

## 🏁 What you built

```
agent.py  (~300 lines with comments and tests, zero dependencies)
├── call_llm / chat          →  conversation memory          (step 1)
├── TOOLS / run_tool         →  tool definitions + execution  (step 2)
├── run_agent                →  the agent loop               (step 3)  ⭐
├── connect_mcp_tools        →  tools discovered over MCP    (step 4)  ← Part 2
└── add_rag_tool             →  knowledge via RAG            (step 5)  ← Part 1
```

```
                    ┌──────────── agent.py ────────────┐
                    │   LLM  ◄──►  run_agent() loop    │
                    └──┬──────────────┬─────────────┬──┘
                       │              │             │
                local tools      MCP server     RAG index
                calculate        (Part 2)       (Part 1)
                get_time         add, notes...  search_handbook
                roll_dice
```

Every agent framework (LangGraph, CrewAI, the OpenAI Agents SDK...) is this
loop plus extra features: retries, parallel tool calls, planning,
memory that outlives one session, and multiple agents talking to each other.

## 🚀 Stretch goals

1. **Streaming:** print the LLM's answer word by word (`"stream": true` in the request).
2. **Confirm dangerous tools:** before running `save_note`, ask the user `y/n`. This is
   how Claude Code asks permission.
3. **Long-term memory:** save `messages` to a JSON file and load it on start.
4. **A web tool:** add `fetch_url(url)` with `urllib` (careful: limit the size of what you return).
5. **System prompt engineering:** give the agent a personality, or rules like
   "always double-check maths with the calculator".
6. **Two agents:** a "researcher" agent whose only tool is `search_handbook`, called as a tool by a "manager" agent.

## ❓ Troubleshooting

| Problem | Fix |
|---|---|
| `TODO: write ... in step N` | You deleted that step's skip-ahead line but haven't finished its TODOs yet. Finish them, or undo the delete. |
| Your change makes no difference | The step's skip-ahead line is still there, so the finished version runs instead of yours. Delete it. |
| The LLM answers maths itself instead of calling `calculate` | Smaller models do this. Improve the tool description or the system prompt, or try a bigger model. |
| `HTTP Error 400` mentioning tools | Your model doesn't support tool calling. Try `sarvam-105b` or `llama3.2`. |
| `FileNotFoundError` in step 4 or 5 | Run from inside `03-first-agent-from-scratch/`: the paths to Part 1 and 2 are relative. |
| Agent says "gave up after too many steps" | It looped. Print `messages` to see what it was doing, or raise `max_steps`. |

---

← **[Part 2: MCP](../02-mcp-from-scratch)** · **[Workshop home](..)**
