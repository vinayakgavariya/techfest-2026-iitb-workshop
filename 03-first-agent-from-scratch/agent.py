"""
Your first AI agent from scratch - TechFest 2026, IIT Bombay
Author: Vinayak Gavariya (https://github.com/vinayakgavariya)

An agent = an LLM + tools + a loop. Pure Python standard library.
Fill in the TODOs step by step (see README.md). Stuck? Every step's
finished file is in checkpoints/.

Run from the 03-first-agent-from-scratch folder:  python3 agent.py [step]
"""
import datetime
import importlib.util
import json
import os
import random
import re
import sys
import urllib.request

# Code we reuse from Part 1 and Part 2 (paths relative to this folder)
MCP_CLIENT_FILE = "../02-mcp-from-scratch/checkpoints/step5_client.py"
MCP_SERVER_FILE = "../02-mcp-from-scratch/checkpoints/step4_tools_call.py"
RAG_FILE = "../01-rag-from-scratch/checkpoints/step5_generation.py"


# ---------------------------------------------------------------
# Skip-ahead helper (given - you don't need to read this).
# Every function you write starts with a line marked "<- skip-ahead".
# That line runs the finished version from checkpoints/step5_rag_tool.py,
# so you can skip any step and the later steps still work.
# Delete the line when you start that step's TODO: then YOUR code runs.
# ---------------------------------------------------------------
FINISHED_FILE = "step5_rag_tool.py"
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


# ---------------------------------------------------------------
# STEP 1: Talk to an LLM - a chatbot with memory
# ---------------------------------------------------------------
def call_llm(messages, tools=None):
    """Send the whole conversation (and optional tools) to an LLM.
    Returns the assistant's message: {"role": "assistant", "content": ..., maybe "tool_calls": [...]}"""
    if os.environ.get("SARVAM_API_KEY"):
        url = "https://api.sarvam.ai/v1/chat/completions"
        headers = {"api-subscription-key": os.environ["SARVAM_API_KEY"]}
        body = {"model": "sarvam-105b", "reasoning_effort": "low"}
    elif os.environ.get("LLM_BASE_URL"):
        url = os.environ["LLM_BASE_URL"].rstrip("/") + "/chat/completions"
        headers = {"Authorization": "Bearer " + os.environ.get("LLM_API_KEY", "none")}
        body = {"model": os.environ.get("LLM_MODEL", "llama3.2")}
    else:
        return fake_llm(messages, tools)  # offline practice mode (bottom of this file)

    body["messages"] = messages
    if tools:
        body["tools"] = tools
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers},
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        message = json.loads(response.read())["choices"][0]["message"]

    content = re.sub(r"<think>.*?</think>", "", message.get("content") or "", flags=re.DOTALL)
    reply = {"role": "assistant", "content": content.strip()}
    if message.get("tool_calls"):
        reply["tool_calls"] = message["tool_calls"]
    return reply


SYSTEM_PROMPT = (
    "You are a helpful assistant at the TechFest 2026 workshop at IIT Bombay. "
    "Use your tools whenever they help. Keep answers short."
)


def chat(messages, user_text):
    """Remember what the user said, ask the LLM, remember its reply too."""
    return finished("chat", step=1)(messages, user_text)  # <- skip-ahead: delete this line when you start TODO 1
    # TODO 1: three lines:
    #   1. append {"role": "user", "content": user_text} to messages
    #   2. reply = call_llm(messages)
    #   3. append reply to messages (that's the bot's "memory"), then return reply["content"]
    return "TODO: write chat() in step 1"


# ---------------------------------------------------------------
# STEP 2: Give the LLM tools (plain Python functions + a description)
# ---------------------------------------------------------------
def calculate(expression):
    """Evaluate a maths expression like (12 * 7) + 5."""
    if not re.fullmatch(r"[\d\s.+\-*/()%]+", expression) or "**" in expression:
        raise ValueError("only numbers and + - * / % ( ) are allowed, and no ** (powers can be huge)")
    return eval(expression, {"__builtins__": {}})  # safe: only maths characters get here


def get_time():
    return datetime.datetime.now().strftime("%A, %d %B %Y, %I:%M %p")


def roll_dice(sides=6):
    return random.randint(1, int(sides))


# name -> python function, so we can run whatever the LLM asks for
TOOL_FUNCTIONS = {"calculate": calculate, "get_time": get_time, "roll_dice": roll_dice}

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
    # TODO 2a: add a definition for "roll_dice" in the same format.
    #          It takes one optional integer argument called "sides".
]


def run_tool(name, arguments):
    """Run a tool the LLM asked for. Always returns text, even when things go wrong."""
    return finished("run_tool", step=2)(name, arguments)  # <- skip-ahead: delete this line when you start TODO 2b
    # TODO 2b:
    #   - if name is not in TOOL_FUNCTIONS, return an "Error: unknown tool ..." string
    #   - `arguments` usually arrives as a JSON string: turn it into a dict with json.loads
    #   - call TOOL_FUNCTIONS[name](**arguments) and return the result as a string
    #   - wrap it in try/except and return f"Error: {error}" if anything fails
    return "TODO: write run_tool() in step 2"


# ---------------------------------------------------------------
# STEP 3: The agent loop - think, act, observe, repeat
# ---------------------------------------------------------------
def run_agent(messages, max_steps=5):
    """Keep calling the LLM until it answers without asking for a tool."""
    return finished("run_agent", step=3)(messages, max_steps)  # <- skip-ahead: delete this line when you start TODO 3
    # TODO 3: repeat at most max_steps times:
    #   1. reply = call_llm(messages, TOOLS) and append it to messages
    #   2. if reply has no "tool_calls": return reply["content"]   (we're done!)
    #   3. otherwise, for each call in reply["tool_calls"]:
    #        name = call["function"]["name"], arguments = call["function"]["arguments"]
    #        result = run_tool(name, arguments)   (print both, it's fun to watch)
    #        append {"role": "tool", "tool_call_id": call["id"], "content": result}
    # If the loop runs out, return a "gave up" message.
    return "TODO: write run_agent() in step 3"


# ---------------------------------------------------------------
# STEP 4: Plug in tools from an MCP server (Part 2!)
# ---------------------------------------------------------------
def import_file(path):
    """Import a .py file by its path, e.g. the MCP client we wrote in Part 2."""
    spec = importlib.util.spec_from_file_location(os.path.basename(path)[:-3], path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_mcp_caller(client, tool_name):
    """Wrap one MCP tool as a normal Python function."""
    def call(**arguments):
        return finished("make_mcp_caller", step=4)(client, tool_name)(**arguments)  # <- skip-ahead: delete this line when you start TODO 4a
        # TODO 4a: send a "tools/call" request with {"name": tool_name, "arguments": arguments}
        #          using client.request(...), then join the "text" of every block in
        #          result["content"] with newlines and return it.
        return "TODO: write make_mcp_caller() in step 4"
    return call


def connect_mcp_tools(server_file=MCP_SERVER_FILE):
    """Start the MCP server, ask for its tools and add them to our agent."""
    return finished("connect_mcp_tools", step=4)(server_file)  # <- skip-ahead: delete this line when you start TODO 4b
    client = import_file(MCP_CLIENT_FILE).MCPClient(server_file)
    client.connect()
    # TODO 4b: for each tool in client.request("tools/list")["tools"]:
    #   - skip it if tool["name"] is already in TOOL_FUNCTIONS
    #   - append {"type": "function", "function": {"name": ..., "description": ...,
    #             "parameters": tool["inputSchema"]}} to TOOLS
    #   - TOOL_FUNCTIONS[tool["name"]] = make_mcp_caller(client, tool["name"])
    return client


# ---------------------------------------------------------------
# STEP 5: Give the agent knowledge - RAG as a tool (Part 1!)
# ---------------------------------------------------------------
def add_rag_tool():
    rag = import_file(RAG_FILE)
    rag.DATA_DIR = os.path.join(os.path.dirname(RAG_FILE), "..", "data")
    store = rag.build_index()

    def search_handbook(query):
        return finished("add_rag_tool.search_handbook", step=5, store=store)(query)  # <- skip-ahead: delete this line when you start TODO 5
        # TODO 5: results = store.search(query, top_k=3) gives (score, item) pairs.
        #         Return one string with "[source] text" for each item, separated by blank lines.
        return "TODO: write search_handbook() in step 5"

    TOOLS.append({"type": "function", "function": {
        "name": "search_handbook",
        "description": "Search the Pixel Chai Labs employee handbook (leave, WiFi, IT, office, "
                       "food, hackathon). Use it for ANY question about Pixel Chai Labs.",
        "parameters": {"type": "object",
                       "properties": {"query": {"type": "string"}},
                       "required": ["query"]}}})
    TOOL_FUNCTIONS["search_handbook"] = search_handbook


# ---------------------------------------------------------------
# Offline practice mode (given - not part of the lesson).
# A pretend LLM that picks tools with keyword rules, so the agent loop
# works without an API key or internet. Real LLMs decide much better!
# ---------------------------------------------------------------
def fake_llm(messages, tools=None):
    last = messages[-1]
    if last["role"] == "tool":
        return {"role": "assistant", "content": "(offline LLM) The tool said: " + last["content"][:300]}
    text = last["content"]
    available = {t["function"]["name"] for t in tools or []}
    maths = [m.strip() for m in re.findall(r"[\d.\s+\-*/()]+", text) if re.search(r"\d\s*[+\-*/]\s*[\d(]", m)]
    if maths and "calculate" in available:
        call = ("calculate", {"expression": maths[0]})
    elif re.search(r"\b(time|date|day)\b", text, re.I) and "get_time" in available:
        call = ("get_time", {})
    elif re.search(r"\b(dice|die|roll)\b", text, re.I) and "roll_dice" in available:
        call = ("roll_dice", {"sides": 6})
    elif re.search(r"\bnotes?\b", text, re.I) and "list_notes" in available:
        call = ("list_notes", {})
    elif "search_handbook" in available:
        call = ("search_handbook", {"query": text})
    else:
        return {"role": "assistant", "content": "(offline LLM) Hi! I'm a pretend LLM. Set SARVAM_API_KEY "
                                                "or LLM_BASE_URL to talk to a real one."}
    return {"role": "assistant", "content": "", "tool_calls": [{
        "id": f"call_{len(messages)}", "type": "function",
        "function": {"name": call[0], "arguments": json.dumps(call[1])}}]}


# ---------------------------------------------------------------
# Tests for each step - run:  python3 agent.py 1   (or 2, 3, 4, 5)
# You don't need to change anything below this line.
# ---------------------------------------------------------------
def chat_loop(use_agent=True):
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    print("Type 'quit' to exit.\n")
    while True:
        try:
            user_text = input("You: ").strip()
        except EOFError:
            break
        if user_text.lower() in {"quit", "exit", "q"}:
            break
        if not user_text:
            continue
        if use_agent:
            messages.append({"role": "user", "content": user_text})
            reply = run_agent(messages)
        else:
            reply = chat(messages, user_text)
        print("Agent:", reply, "\n")


def test_step1():
    print("Step 1: a chatbot with memory (no tools yet).")
    chat_loop(use_agent=False)


def test_step2():
    print("Tools the LLM can see:", [t["function"]["name"] for t in TOOLS])
    print('calculate  ->', run_tool("calculate", '{"expression": "(12 * 7) + 5"}'))
    print('get_time   ->', run_tool("get_time", "{}"))
    print('roll_dice  ->', run_tool("roll_dice", '{"sides": 20}'))
    print('calculate  ->', run_tool("calculate", '{"expression": "import os"}'))
    print('fly        ->', run_tool("fly", "{}"))


def test_step3():
    print("Step 3: an agent with tools:", ", ".join(TOOL_FUNCTIONS))
    chat_loop()


def test_step4():
    client = connect_mcp_tools()
    print("Step 4: tools (local + MCP):", ", ".join(TOOL_FUNCTIONS))
    chat_loop()
    client.close()


def test_step5():
    client = connect_mcp_tools()
    add_rag_tool()
    print("Step 5: tools (local + MCP + RAG):", ", ".join(TOOL_FUNCTIONS))
    chat_loop()
    client.close()


if __name__ == "__main__":
    tests = {"1": test_step1, "2": test_step2, "3": test_step3, "4": test_step4, "5": test_step5}
    step = sys.argv[1] if len(sys.argv) > 1 else "5"
    if step not in tests:
        sys.exit("Usage: python3 agent.py [1-5]")
    tests[step]()
