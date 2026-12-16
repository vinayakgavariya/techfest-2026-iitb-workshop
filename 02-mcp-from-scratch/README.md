# Part 2: Build MCP from Scratch 🔌

> **TechFest 2026 · IIT Bombay** · Workshop by [Vinayak Gavariya](https://github.com/vinayakgavariya)
>
> ⏱️ ~35 minutes · 🐍 Python 3.8+ · 📦 **zero pip installs**

You'll write a working **Model Context Protocol** server, the thing that lets
Claude, Cursor, VS Code and other AI apps use *your* tools, without any SDK.
Then you'll write a client for it too, and plug your server into a real AI app.

---

## What is MCP?

An LLM on its own can only produce text. To *do* things (read files, query a
database, check the time) it needs **tools**. Before MCP, every AI app had its
own way of plugging tools in, so you had to rebuild every integration for
every app.

**MCP is a standard plug.** Write a tool server once, and any MCP-compatible
app can use it.

```
┌──────────────────────┐                        ┌──────────────────────┐
│  HOST (AI app)       │      JSON-RPC 2.0      │  MCP SERVER (you!)   │
│  Claude / Cursor /   │ ─────── stdin ───────► │                      │
│  VS Code / your app  │ ◄────── stdout ─────── │  tools: add,         │
│  ┌────────────────┐  │                        │   get_time, notes... │
│  │  MCP client    │  │                        │                      │
│  └────────────────┘  │                        │  logs ──► stderr     │
└──────────────────────┘                        └──────────────────────┘
```

The big secret: **MCP over stdio is just JSON lines.** The host starts your
program, writes one JSON message per line to its **stdin**, and reads one JSON
message per line from its **stdout**. That's the whole transport.

### The conversation we'll implement

```
client                                     server
  │ ── initialize (versions, client info) ──► │   Step 2
  │ ◄── result (version, capabilities) ────── │
  │ ── notifications/initialized ───────────► │   (no reply: it's a notification)
  │ ── tools/list ──────────────────────────► │   Step 3
  │ ◄── result: [add, get_time, ...] ──────── │
  │ ── tools/call {name: add, a: 2, b: 40} ─► │   Step 4
  │ ◄── result: "42" ──────────────────────── │
```

### JSON-RPC 2.0 in 30 seconds

Every message has `"jsonrpc": "2.0"`. There are three kinds:

```jsonc
// Request: has an id, expects a response with the SAME id
{"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}

// Response: either "result" or "error"
{"jsonrpc": "2.0", "id": 1, "result": {"tools": []}}
{"jsonrpc": "2.0", "id": 1, "error": {"code": -32601, "message": "Method not found"}}

// Notification: no id, and you must NOT reply
{"jsonrpc": "2.0", "method": "notifications/initialized"}
```

---

## How this workshop works

> 🧰 **First time here?** Do **[Step 0: Setup](../SETUP.md)** first: install Python and git, download the code, and check it runs (~10 min).

Then, from the `techfest-2026-iitb-workshop` folder:

```bash
cd 02-mcp-from-scratch
```

Open **[`server.py`](server.py)**. The plumbing is written; the protocol
logic is marked `# TODO`. For each step: read the idea, delete the skip-ahead line(s), fill in the TODOs,
test by piping JSON into the server, and use **Show solution** if you're stuck.

### ⏭️ The skip-ahead lines

Every function you'll write starts with one line marked `# <- skip-ahead`, like this:

```python
def handle_initialize(params):
    return finished("handle_initialize", step=2)(params)  # <- skip-ahead: delete this line when you start TODO 2
```

That line runs the **finished** version from `checkpoints/step4_tools_call.py`. So `server.py`
works from the very first minute, every command in this guide gives the right
output, and if you skip a step, the later steps still work.

- ✏️ **Starting a TODO? Delete its skip-ahead line first.** From then on, *your* code runs.
- 👀 While a step still uses the finished version, you'll see a reminder like
  `[skip-ahead] step 2 isn't written yet ...` in the output.
- 🆘 **Fell behind?** Just move on to the next step. The skip-ahead lines cover what you missed.

Before you start, read the top of `server.py` (5 min). It has three helpers
that everything else uses:

- `log()` writes to **stderr**. ⚠️ This is the #1 MCP bug: a stray `print()`
  to stdout corrupts the protocol and the host disconnects.
- `send()` writes one JSON message as one line to **stdout**.
- `@method("name")` is a decorator that registers a function as the handler
  for a JSON-RPC method in the `HANDLERS` dict. Adding a feature means adding one function.

At the bottom, `main()` reads stdin line by line and passes each message to
`handle_message()`. That's where you start.

---

## Step 1: Dispatch messages (8 min)

The server's life: read a line → parse JSON → find the handler → send back
a response with the **same id**. Messages without an id are notifications:
log them, never answer (already done for you). `ping` is already registered,
so it's our first test.

**📝 Your task:** fill in `TODO 1a`, `1b` and `1c` in `handle_message()`.

Test it by piping a request in by hand. You're playing the role of the AI app!

```bash
echo '{"jsonrpc":"2.0","id":1,"method":"ping"}' | python3 server.py
```

```
[server] started with methods: ping, initialize, tools/list, tools/call
{"jsonrpc": "2.0", "id": 1, "result": {}}
```

The `[server]` line came through stderr; the JSON came through stdout.

<details>
<summary>💡 Show solution</summary>

```python
# ---------------------------------------------------------------
# The main loop: read a line, handle it, write a line. Forever.
# ---------------------------------------------------------------
def handle_message(message):
    method_name = message.get("method")
    message_id = message.get("id")

    if message_id is None:
        # No id = a notification (e.g. "notifications/initialized"). Never reply.
        log(f"notification: {method_name}")
        return

    handler = HANDLERS.get(method_name)
    if handler is None:
        send({"jsonrpc": "2.0", "id": message_id,
              "error": {"code": -32601, "message": f"Method not found: {method_name}"}})
        return

    try:
        result = handler(message.get("params") or {})
        send({"jsonrpc": "2.0", "id": message_id, "result": result})
    except JsonRpcError as error:
        send({"jsonrpc": "2.0", "id": message_id,
              "error": {"code": error.code, "message": error.message}})
    except Exception as error:
        log(f"crashed while handling {method_name}: {error!r}")
        send({"jsonrpc": "2.0", "id": message_id,
              "error": {"code": -32603, "message": f"Internal error: {error}"}})


def main():
    log(f"started with methods: {', '.join(HANDLERS)}")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            send({"jsonrpc": "2.0", "id": None,
                  "error": {"code": -32700, "message": "Parse error"}})
            continue
        handle_message(message)


if __name__ == "__main__":
    main()
```

</details>

> 💡 **Try it:** send `{"jsonrpc":"2.0","id":7,"method":"pizza"}` and then `hello`.
> You'll get error `-32601` (method not found) and `-32700` (parse error).

---

## Step 2: The handshake, `initialize` (5 min)

The first thing every client sends is `initialize`. The two sides agree on
a **protocol version** and announce their **capabilities**. We say
`"tools": {}`, meaning "I offer tools". (Servers can also offer `resources`
and `prompts`; see the stretch goals.)

**📝 Your task:** fill in `TODO 2` in `handle_initialize()`.

Test the full handshake: `initialize`, then the `initialized` notification:

```bash
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"me","version":"0.1"}}}' \
  '{"jsonrpc":"2.0","method":"notifications/initialized"}' \
  | python3 server.py
```

```
[server] started with methods: ping, initialize, tools/list, tools/call
[server] client connected: me 0.1
{"jsonrpc": "2.0", "id": 1, "result": {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}}, "serverInfo": {"name": "techfest-mcp", "version": "1.0.0"}, "instructions": "A demo server with a calculator, a clock and a notebook."}}
[server] notification: notifications/initialized
```

Notice: one request, so one response. The notification got logged but no reply.

<details>
<summary>💡 Show solution</summary>

```python
# ---------------------------------------------------------------
# STEP 2: The handshake - initialize
# ---------------------------------------------------------------
SUPPORTED_VERSIONS = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"]


@method("initialize")
def handle_initialize(params):
    client = params.get("clientInfo", {})
    log(f"client connected: {client.get('name')} {client.get('version')}")
    requested = params.get("protocolVersion")
    # Agree on the client's version if we support it, otherwise offer our latest.
    version = requested if requested in SUPPORTED_VERSIONS else SUPPORTED_VERSIONS[0]
    return {
        "protocolVersion": version,
        "capabilities": {"tools": {}},  # "I can offer tools"
        "serverInfo": {"name": "techfest-mcp", "version": "1.0.0"},
        "instructions": "A demo server with a calculator, a clock and a notebook.",
    }
```

</details>

---

## Step 3: Describe your tools, `tools/list` (8 min)

This is where it gets fun. A tool is:

1. a **name**
2. a **description**: the LLM reads this to decide *when* to use the tool, so write it well!
3. an **inputSchema** ([JSON Schema](https://json-schema.org)): what arguments it takes

The `@tool(...)` decorator should store both the Python function *and* its
description in the `TOOLS` dictionary. The six tools (a calculator, a clock,
a word counter, and a tiny notebook that saves to `notes.json`) are already
written. Read them; they're plain Python.

**📝 Your task:** fill in `TODO 3a` (inside the `tool` decorator) and `TODO 3b` (`handle_tools_list`).

```bash
echo '{"jsonrpc":"2.0","id":3,"method":"tools/list"}' | python3 server.py | python3 -m json.tool
```

You should see all six tools with their names, descriptions and schemas.

<details>
<summary>💡 Show solution</summary>

```python
# ---------------------------------------------------------------
# STEP 3: Describe our tools - tools/list
# ---------------------------------------------------------------
NOTES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "notes.json")

# tool name -> {"function": python function, "definition": what the LLM sees}
TOOLS = {}


def tool(name, description, properties, required=()):
    def register(function):
        TOOLS[name] = {
            "function": function,
            "definition": {
                "name": name,
                "description": description,
                "inputSchema": {  # JSON Schema for the arguments
                    "type": "object",
                    "properties": properties,
                    "required": list(required),
                },
            },
        }
        return function
    return register


@tool("add", "Add two numbers.",
      {"a": {"type": "number"}, "b": {"type": "number"}}, ["a", "b"])
def add(a, b):
    return a + b


@tool("get_time", "Get the current date and time on this computer.", {})
def get_time():
    return datetime.datetime.now().strftime("%A, %d %B %Y, %I:%M %p")


@tool("count_words", "Count the words and characters in a piece of text.",
      {"text": {"type": "string"}}, ["text"])
def count_words(text):
    return f"{len(text.split())} words, {len(text)} characters"


def load_notes():
    if not os.path.exists(NOTES_FILE):
        return {}
    with open(NOTES_FILE, encoding="utf-8") as f:
        return json.load(f)


@tool("save_note", "Save a note under a title. Replaces any note with the same title.",
      {"title": {"type": "string"}, "content": {"type": "string"}}, ["title", "content"])
def save_note(title, content):
    notes = load_notes()
    notes[title] = content
    with open(NOTES_FILE, "w", encoding="utf-8") as f:
        json.dump(notes, f, indent=2)
    return f"Saved note '{title}'."


@tool("list_notes", "List the titles of all saved notes.", {})
def list_notes():
    titles = list(load_notes())
    return "\n".join(titles) if titles else "No notes yet."


@tool("read_note", "Read a saved note by its title.",
      {"title": {"type": "string"}}, ["title"])
def read_note(title):
    notes = load_notes()
    if title not in notes:
        raise ValueError(f"No note called '{title}'. Try list_notes first.")
    return notes[title]


@method("tools/list")
def handle_tools_list(params):
    return {"tools": [t["definition"] for t in TOOLS.values()]}
```

</details>

> 🧠 **Key insight:** the LLM never sees your Python code. It only sees the
> name, description and schema. That's the "menu" it orders from.

---

## Step 4: Run a tool, `tools/call` (6 min)

The client sends a tool name plus arguments. We look up the function, call it
with `**arguments`, and wrap the return value as MCP **content**.

There are two kinds of failure, and the difference matters:

- **Unknown tool** → JSON-RPC **error** (the client did something invalid).
- **The tool itself failed** (e.g. note not found) → a normal **result** with
  `"isError": true`. The LLM can read the message and try something else.

**📝 Your task:** fill in `TODO 4a`, `4b` and `4c` in `handle_tools_call()`.

```bash
echo '{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"add","arguments":{"a":2,"b":40}}}' | python3 server.py
```

```
[server] started with methods: ping, initialize, tools/list, tools/call
[server] calling add({'a': 2, 'b': 40})
{"jsonrpc": "2.0", "id": 4, "result": {"content": [{"type": "text", "text": "42"}], "isError": false}}
```

<details>
<summary>💡 Show solution</summary>

```python
# ---------------------------------------------------------------
# STEP 4: Actually run a tool - tools/call
# ---------------------------------------------------------------
@method("tools/call")
def handle_tools_call(params):
    name = params.get("name")
    arguments = params.get("arguments") or {}
    if name not in TOOLS:
        raise JsonRpcError(-32602, f"Unknown tool: {name}")  # protocol error
    log(f"calling {name}({arguments})")
    try:
        result = TOOLS[name]["function"](**arguments)
        return {"content": [{"type": "text", "text": str(result)}], "isError": False}
    except Exception as error:
        # Tool errors are returned as results, so the LLM can read them and retry.
        return {"content": [{"type": "text", "text": f"Error: {error}"}], "isError": True}
```

</details>

🎉 **That's a complete MCP server**, in ~220 lines of plain Python.

---

## Step 5: Write a client too (8 min)

Typing JSON by hand gets old. Let's write the *other* side: the part that
lives inside Claude or Cursor. Open **[`client.py`](client.py)**. It
starts the server as a **child process** (`subprocess.Popen`) with pipes on
stdin/stdout, and has a little command prompt at the bottom. The three
methods that actually speak the protocol are TODOs.

**📝 Your task:** fill in `TODO 5a` (`request`), `5b` (`notify`) and `5c` (`connect`).

```bash
python3 client.py server.py
```

```
Connected to techfest-mcp (protocol 2025-06-18)

Tools:
  - add: Add two numbers.
  - get_time: Get the current date and time on this computer.
  - count_words: Count the words and characters in a piece of text.
  - save_note: Save a note under a title. Replaces any note with the same title.
  - list_notes: List the titles of all saved notes.
  - read_note: Read a saved note by its title.

Call a tool like:  add {"a": 2, "b": 3}     (or "quit")

> 5

> Saved note 'techfest'.

> MCP is just JSON over stdin!

> ERROR: Error: No note called 'nope'. Try list_notes first.

>
```

(You'll also see the server's `[server] ...` logs in between, because the
client doesn't capture stderr.)

<details>
<summary>💡 Show solution</summary>

```python
#!/usr/bin/env python3
"""
MCP client from scratch - TechFest 2026, IIT Bombay
Author: Vinayak Gavariya (https://github.com/vinayakgavariya)

Starts an MCP server as a child process and talks to it over stdin/stdout.
Usage:  python3 client.py server.py
"""
import json
import subprocess
import sys


class MCPClient:
    def __init__(self, server_script):
        # The server's stderr is not captured, so its logs show up in our terminal.
        self.process = subprocess.Popen(
            [sys.executable, server_script],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        )
        self.next_id = 1

    def _write(self, message):
        self.process.stdin.write(json.dumps(message) + "\n")
        self.process.stdin.flush()

    def request(self, method, params=None):
        """Send a request (has an id) and wait for the matching response."""
        message = {"jsonrpc": "2.0", "id": self.next_id, "method": method}
        if params is not None:
            message["params"] = params
        self.next_id += 1
        self._write(message)

        line = self.process.stdout.readline()
        if not line:
            raise RuntimeError("Server closed the connection (did it crash?)")
        response = json.loads(line)
        if "error" in response:
            raise RuntimeError(f"{response['error']['code']}: {response['error']['message']}")
        return response["result"]

    def notify(self, method, params=None):
        """Send a notification (no id, no response)."""
        message = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            message["params"] = params
        self._write(message)

    def connect(self):
        result = self.request("initialize", {
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "techfest-client", "version": "1.0.0"},
        })
        self.notify("notifications/initialized")
        return result

    def close(self):
        self.process.stdin.close()
        self.process.wait()


def main():
    server_script = sys.argv[1] if len(sys.argv) > 1 else "server.py"
    client = MCPClient(server_script)

    info = client.connect()
    print(f"Connected to {info['serverInfo']['name']} (protocol {info['protocolVersion']})")

    tools = client.request("tools/list")["tools"]
    print("\nTools:")
    for t in tools:
        print(f"  - {t['name']}: {t['description']}")

    print('\nCall a tool like:  add {"a": 2, "b": 3}     (or "quit")')
    while True:
        try:
            line = input("\n> ").strip()
        except EOFError:
            break
        if line in {"quit", "exit", "q"}:
            break
        if not line:
            continue
        name, _, raw_args = line.partition(" ")
        try:
            arguments = json.loads(raw_args) if raw_args else {}
            result = client.request("tools/call", {"name": name, "arguments": arguments})
            for block in result["content"]:
                print(("ERROR: " if result.get("isError") else "") + block["text"])
        except (json.JSONDecodeError, RuntimeError) as error:
            print(f"Oops: {error}")

    client.close()


if __name__ == "__main__":
    main()
```

</details>

🆘 Full client: [`checkpoints/step5_client.py`](checkpoints/step5_client.py)

---

## Step 6: Plug it into a real AI app (5 min)

Now the payoff: a real LLM using **your** tools.

> 🌐 **In a GitHub Codespace?** Desktop apps on your laptop can't reach a server running in the cloud, so watch the instructor's demo for this step (or try it later on your own laptop). Use the **absolute path** to
your `server.py` (run `pwd` to get it). Pick whichever app you have:

**Claude Code** (CLI):
```bash
claude mcp add techfest -- python3 /ABSOLUTE/PATH/TO/server.py
```

**Claude Desktop**: Settings → Developer → Edit Config, then add:
```json
{
  "mcpServers": {
    "techfest": {
      "command": "python3",
      "args": ["/ABSOLUTE/PATH/TO/server.py"]
    }
  }
}
```
Restart Claude Desktop. **Cursor** (`~/.cursor/mcp.json`) and **VS Code**
(`.vscode/mcp.json`, using the key `"servers"` instead of `"mcpServers"`) use
the same format.

**MCP Inspector** (a web UI for debugging, needs Node.js):
```bash
npx @modelcontextprotocol/inspector python3 server.py
```

Then ask the AI:

- *"What time is it?"*
- *"Save a note called 'shopping' with: milk, chai patti, Parle-G"*
- *"What notes do I have? Read me the shopping one."*
- *"How many words are in the first paragraph of the Indian national pledge?"*

Watch your server's logs: you'll see the LLM decide on its own which tool to call.

> 🪟 **Windows:** use `python` instead of `python3`, and write paths with
> double backslashes in JSON: `"C:\\Users\\you\\server.py"`.

---

## 🏁 What you built

```
server.py  (~220 lines, zero dependencies)
├── send / log                 →  stdio transport (stdout = protocol, stderr = logs)
├── HANDLERS + @method         →  JSON-RPC dispatch
├── initialize                 →  version + capability negotiation
├── TOOLS + @tool              →  tool registry with JSON Schemas
├── tools/list, tools/call     →  the MCP tools API
└── main loop                  →  requests, notifications, errors

client.py  (~100 lines)        →  what lives inside Claude / Cursor
```

Official SDKs (like the `mcp` Python package) do exactly this, plus extra
transports, validation and convenience on top. In
**[Part 3](../03-first-agent-from-scratch)** your own agent will use this
server through this client.

## 🚀 Stretch goals

1. **Your own tool:** `roll_dice(sides)`, `convert_currency(...)`, `todays_mess_menu()`... Just add a `@tool`.
2. **Resources:** add `"resources": {}` to capabilities and implement `resources/list`
   and `resources/read` so the AI can read your notes as documents.
3. **Prompts:** implement `prompts/list` and `prompts/get` to ship reusable prompt templates.
4. **RAG over MCP:** import your code from Part 1 and expose a `search_handbook(query)` tool.
   Now Claude can answer Pixel Chai Labs questions!
5. **HTTP transport:** serve the same JSON-RPC over HTTP with `http.server` (MCP calls this "Streamable HTTP").

## ❓ Troubleshooting

| Problem | Fix |
|---|---|
| `TODO: write ... in step N` errors | You deleted that step's skip-ahead line but haven't finished its TODOs yet. Finish them, or undo the delete. |
| Your change makes no difference | The step's skip-ahead line is still there, so the finished version runs instead of yours. Delete it. |
| Host says server disconnected / invalid JSON | Something printed to **stdout**. Use `log()` for everything. |
| Server seems to hang when you run it alone | That's normal: it's waiting for JSON on stdin. Pipe input in, or press Ctrl+D (Ctrl+Z then Enter on Windows). |
| Tool doesn't show up in Claude | Use an absolute path, restart the app, and check the app's MCP logs. |
| `TypeError: ... unexpected keyword argument` | The arguments don't match your function's parameters. Check `inputSchema`. |

## 📚 Learn more

- MCP specification: [modelcontextprotocol.io/specification](https://modelcontextprotocol.io/specification)
- JSON-RPC 2.0 spec: [jsonrpc.org/specification](https://www.jsonrpc.org/specification)

---

← **[Part 1: RAG](../01-rag-from-scratch)** · Next up: **[Part 3: Your First Agent →](../03-first-agent-from-scratch)**
