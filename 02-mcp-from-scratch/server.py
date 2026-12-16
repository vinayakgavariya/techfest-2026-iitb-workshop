#!/usr/bin/env python3
"""
MCP server from scratch - TechFest 2026, IIT Bombay
Author: Vinayak Gavariya (https://github.com/vinayakgavariya)

Speaks the Model Context Protocol (MCP) over stdio using JSON-RPC 2.0.
No pip installs. Pure Python standard library.
Fill in the TODOs step by step (see README.md). Stuck? Every step's
finished file is in checkpoints/.

GOLDEN RULE: stdout is ONLY for protocol messages. Every log goes to stderr.
"""
import datetime
import json
import os
import sys


def log(*args):
    """Print to stderr so we never corrupt the protocol on stdout."""
    print("[server]", *args, file=sys.stderr, flush=True)


# ---------------------------------------------------------------
# Skip-ahead helper (given - you don't need to read this).
# Every function you write starts with a line marked "<- skip-ahead".
# That line runs the finished version from checkpoints/step4_tools_call.py,
# so you can skip any step and the later steps still work.
# Delete the line when you start that step's TODO: then YOUR code runs.
# ---------------------------------------------------------------
FINISHED_FILE = "step4_tools_call.py"
_skipped_steps = set()
_finished_cache = {}


def finished(name, step, quiet=False, **closure):
    """Return the finished version of `name` (e.g. "VectorStore.search") from FINISHED_FILE."""
    if step not in _skipped_steps and not quiet:
        _skipped_steps.add(step)
        print(f"[skip-ahead] step {step} isn't written yet, so {name}() is using the finished "
              f"code from checkpoints/{FINISHED_FILE}", file=sys.stderr, flush=True)
    if name in _finished_cache and not closure:
        return _finished_cache[name]
    import ast
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "checkpoints", FINISHED_FILE)
    if not os.path.exists(path):
        path = os.path.join(here, FINISHED_FILE)  # we're already inside checkpoints/
    with open(path, encoding="utf-8") as f:
        node = ast.parse(f.read())
    for part in name.split("."):
        node = next(n for n in ast.walk(node)
                    if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name == part)
    node.decorator_list = []
    scope = dict(globals(), **closure) if closure else globals()
    namespace = {}
    exec(compile(ast.Module(body=[node], type_ignores=[]), path, "exec"), scope, namespace)
    if not closure:
        _finished_cache[name] = namespace[node.name]
    return namespace[node.name]


def send(message):
    """Write one JSON-RPC message as a single line on stdout."""
    sys.stdout.write(json.dumps(message) + "\n")
    sys.stdout.flush()


class JsonRpcError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


# method name -> python function, filled in by the @method decorator
HANDLERS = {}


def method(name):
    def register(function):
        HANDLERS[name] = function
        return function
    return register


# ---------------------------------------------------------------
# STEP 1: The simplest possible method - ping
# ---------------------------------------------------------------
@method("ping")
def handle_ping(params):
    return {}


# ---------------------------------------------------------------
# STEP 2: The handshake - initialize
# ---------------------------------------------------------------
SUPPORTED_VERSIONS = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"]


@method("initialize")
def handle_initialize(params):
    return finished("handle_initialize", step=2)(params)  # <- skip-ahead: delete this line when you start TODO 2
    client = params.get("clientInfo", {})
    log(f"client connected: {client.get('name')} {client.get('version')}")
    # TODO 2: agree on a protocol version and introduce ourselves. Return a dict with:
    #   "protocolVersion": the client's params["protocolVersion"] if it's in SUPPORTED_VERSIONS,
    #                      otherwise SUPPORTED_VERSIONS[0]
    #   "capabilities":    {"tools": {}}          <- "I can offer tools"
    #   "serverInfo":      {"name": "techfest-mcp", "version": "1.0.0"}
    #   "instructions":    one sentence describing your server (optional)
    raise NotImplementedError("TODO: write handle_initialize() in step 2")


# ---------------------------------------------------------------
# STEP 3: Describe our tools - tools/list
# ---------------------------------------------------------------
NOTES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "notes.json")

# tool name -> {"function": python function, "definition": what the LLM sees}
TOOLS = {}


def tool(name, description, properties, required=()):
    def register(function):
        return finished("tool", step=3, quiet=True)(name, description, properties, required)(function)  # <- skip-ahead: delete this line when you start TODO 3a
        # TODO 3a: store this tool in TOOLS[name] as a dict with two keys:
        #   "function":   the python function
        #   "definition": {"name": ..., "description": ...,
        #                  "inputSchema": {"type": "object", "properties": properties,
        #                                  "required": list(required)}}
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
    return finished("handle_tools_list", step=3)(params)  # <- skip-ahead: delete this line when you start TODO 3b
    # TODO 3b: return {"tools": [...]} with the "definition" of every tool in TOOLS
    raise NotImplementedError("TODO: write handle_tools_list() in step 3")


# ---------------------------------------------------------------
# STEP 4: Actually run a tool - tools/call
# ---------------------------------------------------------------
@method("tools/call")
def handle_tools_call(params):
    return finished("handle_tools_call", step=4)(params)  # <- skip-ahead: delete this line when you start TODO 4
    name = params.get("name")
    arguments = params.get("arguments") or {}
    # TODO 4a: if name is not in TOOLS, raise JsonRpcError(-32602, f"Unknown tool: {name}")
    # TODO 4b: call TOOLS[name]["function"](**arguments) and return
    #            {"content": [{"type": "text", "text": str(result)}], "isError": False}
    # TODO 4c: if the tool raises an exception, DON'T crash - return the same shape with
    #            "text": f"Error: {error}" and "isError": True  (so the LLM can read it)
    raise NotImplementedError("TODO: write handle_tools_call() in step 4")


# ---------------------------------------------------------------
# The main loop: read a line, handle it, write a line. Forever.
# ---------------------------------------------------------------
def handle_message(message):
    return finished("handle_message", step=1)(message)  # <- skip-ahead: delete this line when you start TODO 1
    method_name = message.get("method")
    message_id = message.get("id")

    if message_id is None:
        # No id = a notification (e.g. "notifications/initialized"). Never reply.
        log(f"notification: {method_name}")
        return

    # TODO 1a: look up the handler: handler = HANDLERS.get(method_name)
    #          If it's None, send an error response with code -32601 ("Method not found") and return.
    #
    # TODO 1b: call handler(message.get("params") or {}) and send
    #          {"jsonrpc": "2.0", "id": message_id, "result": <what it returned>}
    #
    # TODO 1c: wrap the call in try/except:
    #          - JsonRpcError as error -> error response with error.code and error.message
    #          - any other Exception   -> error response with code -32603 ("Internal error")
    send({"jsonrpc": "2.0", "id": message_id,
          "error": {"code": -32603, "message": "TODO: write handle_message() in step 1"}})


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
