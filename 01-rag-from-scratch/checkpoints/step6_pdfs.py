"""
RAG from scratch - TechFest 2026, IIT Bombay
Author: Vinayak Gavariya (https://github.com/vinayakgavariya)

Retrieval-Augmented Generation in pure Python. No pip installs.
Fill in the TODOs step by step (see README.md). Stuck? Every step's
finished file is in checkpoints/.

Run from the 01-rag-from-scratch folder:  python3 rag.py [step]
"""
import glob
import json
import math
import os
import re
import sys
import urllib.request
from collections import Counter

DATA_DIR = "data"

# ---------------------------------------------------------------
# Skip-ahead helper (given - you don't need to read this).
# Every function you write starts with a line marked "<- skip-ahead".
# That line runs the finished version from checkpoints/step5_generation.py,
# so you can skip any step and the later steps still work.
# Delete the line when you start that step's TODO: then YOUR code runs.
# ---------------------------------------------------------------
FINISHED_FILE = "step5_generation.py"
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
# STEP 1: Load documents (.txt and .pdf - see STEP 6) and split them into chunks
# ---------------------------------------------------------------
def read_pdf(path):
    """Return [(page_number, text), ...] for a PDF. Needs: pip install pypdf"""
    from pypdf import PdfReader  # imported here so the rest works without pypdf
    reader = PdfReader(path)
    return [(n, page.extract_text() or "") for n, page in enumerate(reader.pages, start=1)]


def load_documents(folder):
    """Read every .txt and .pdf file in `folder` into a list of {"source", "text"}."""
    documents = []
    for path in sorted(glob.glob(os.path.join(folder, "*"))):
        name = os.path.basename(path)
        if path.endswith(".txt"):
            with open(path, encoding="utf-8") as f:
                documents.append({"source": name, "text": f.read()})
        elif path.endswith(".pdf"):
            try:
                pages = read_pdf(path)
            except ImportError:
                print(f"Skipping {name}: run 'pip install pypdf' to read PDFs")
                continue
            for page_number, text in pages:  # one document per page -> page-level citations
                documents.append({"source": f"{name} (page {page_number})", "text": text})
    return documents


def chunk_text(text, chunk_size=50, overlap=10):
    """Split text into windows of `chunk_size` words that overlap a little."""
    words = text.split()
    chunks = []
    step = chunk_size - overlap
    for start in range(0, len(words), step):
        chunks.append(" ".join(words[start:start + chunk_size]))
        if start + chunk_size >= len(words):
            break
    return chunks


def make_chunks(documents):
    """Chunk every document, remembering which file each chunk came from."""
    chunks = []
    for doc in documents:
        for piece in chunk_text(doc["text"]):
            chunks.append({"source": doc["source"], "text": piece})
    return chunks


# ---------------------------------------------------------------
# STEP 2: Turn text into vectors (embeddings) with TF-IDF
# ---------------------------------------------------------------
STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "to", "of", "and",
    "or", "in", "on", "at", "for", "with", "by", "it", "this", "that", "as",
    "from", "what", "how", "do", "does", "i", "you", "we", "can", "my", "your",
    "get", "there", "which", "who", "when", "many", "much",
}


def tokenize(text):
    """'How many Leaves do I get?' -> ['leave']"""
    tokens = []
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        if word in STOPWORDS:
            continue
        if len(word) > 3 and word.endswith("s"):  # a tiny "stemmer": leaves -> leave
            word = word[:-1]
        tokens.append(word)
    return tokens


class TfidfEmbedder:
    """Rare words get a high weight, common words get a low weight."""

    def fit(self, texts):
        all_tokens = [tokenize(t) for t in texts]
        self.vocab = sorted({word for tokens in all_tokens for word in tokens})
        self.index = {word: i for i, word in enumerate(self.vocab)}
        # Document frequency: in how many chunks does each word appear?
        df = Counter(word for tokens in all_tokens for word in set(tokens))
        n = len(texts)
        self.idf = {word: math.log((1 + n) / (1 + df[word])) + 1 for word in self.vocab}

    def embed(self, text):
        counts = Counter(tokenize(text))
        total = sum(counts.values()) or 1
        vector = [0.0] * len(self.vocab)
        for word, count in counts.items():
            if word in self.index:  # words we never saw are ignored
                vector[self.index[word]] = (count / total) * self.idf[word]
        return vector


# ---------------------------------------------------------------
# STEP 3: Find the most similar chunks (retrieval)
# ---------------------------------------------------------------
def cosine_similarity(a, b):
    """1.0 = pointing the same way (very similar), 0.0 = nothing in common."""
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


class VectorStore:
    """A (very) tiny vector database: a list of chunks plus their vectors."""

    def __init__(self, embedder):
        self.embedder = embedder
        self.items = []

    def add(self, chunks):
        for chunk in chunks:
            self.items.append({**chunk, "vector": self.embedder.embed(chunk["text"])})

    def search(self, query, top_k=3):
        query_vector = self.embedder.embed(query)
        scored = [(cosine_similarity(query_vector, item["vector"]), item) for item in self.items]
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return scored[:top_k]


def build_index():
    """Steps 1 + 2 + 3 together: documents -> chunks -> vectors -> store."""
    chunks = make_chunks(load_documents(DATA_DIR))
    embedder = TfidfEmbedder()
    embedder.fit([c["text"] for c in chunks])
    store = VectorStore(embedder)
    store.add(chunks)
    return store


# ---------------------------------------------------------------
# STEP 4: Augment - put the retrieved chunks into the prompt
# ---------------------------------------------------------------
def build_prompt(question, results):
    context = "\n\n".join(
        f"[{i}] (source: {item['source']})\n{item['text']}"
        for i, (score, item) in enumerate(results, start=1)
    )
    return f"""You are a helpful assistant for Pixel Chai Labs employees.
Answer the question using ONLY the context below.
If the answer is not in the context, say "I don't know based on the documents."
Cite the context you used like [1] or [2].

Context:
{context}

Question: {question}
Answer:"""


# ---------------------------------------------------------------
# STEP 5: Generate - send the prompt to an LLM
# ---------------------------------------------------------------
def ask_llm(prompt):
    """Call any OpenAI-compatible chat API using only the standard library.

    - SARVAM_API_KEY set  -> Sarvam AI (sarvam-105b)
    - LLM_BASE_URL set    -> any OpenAI-compatible server (Ollama, OpenAI, Groq, ...)
    - nothing set         -> returns None (offline mode)
    """
    if os.environ.get("SARVAM_API_KEY"):
        url = "https://api.sarvam.ai/v1/chat/completions"
        headers = {"api-subscription-key": os.environ["SARVAM_API_KEY"]}
        body = {"model": "sarvam-105b", "reasoning_effort": None}  # None = no thinking, faster
    elif os.environ.get("LLM_BASE_URL"):
        url = os.environ["LLM_BASE_URL"].rstrip("/") + "/chat/completions"
        headers = {"Authorization": "Bearer " + os.environ.get("LLM_API_KEY", "none")}
        body = {"model": os.environ.get("LLM_MODEL", "llama3.2")}
    else:
        return None

    body["messages"] = [{"role": "user", "content": prompt}]
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers},
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        data = json.loads(response.read())
    answer = data["choices"][0]["message"]["content"] or ""
    return re.sub(r"<think>.*?</think>", "", answer, flags=re.DOTALL).strip()


def answer(store, question, top_k=3):
    """The whole RAG pipeline in three lines: Retrieve -> Augment -> Generate."""
    results = store.search(question, top_k=top_k)
    prompt = build_prompt(question, results)
    return ask_llm(prompt), results


# ---------------------------------------------------------------
# Tests for each step - run:  python3 rag.py 1   (or 2, 3, 4, 5)
# You don't need to change anything below this line.
# ---------------------------------------------------------------

def test_step1():
    documents = load_documents(DATA_DIR)
    print(f"Loaded {len(documents)} documents")
    chunks = make_chunks(documents)
    print(f"Created {len(chunks)} chunks\n")
    for chunk in chunks[:3]:
        print(f"[{chunk['source']}] {chunk['text'][:80]}...")


def test_step2():
    chunks = make_chunks(load_documents(DATA_DIR))
    embedder = TfidfEmbedder()
    embedder.fit([c["text"] for c in chunks])
    print(f"Vocabulary size: {len(embedder.vocab)} words\n")

    question = "How many casual leaves do I get?"
    print("Tokens:", tokenize(question))
    vector = embedder.embed(question)
    print(f"Vector length: {len(vector)}")
    print("Non-zero entries:", {embedder.vocab[i]: round(v, 3) for i, v in enumerate(vector) if v})


def test_step3():
    store = build_index()
    for question in ["How many casual leaves do I get?", "What is the WiFi password?"]:
        print(f"\nQ: {question}")
        for score, item in store.search(question):
            print(f"  {score:.3f}  [{item['source']}] {item['text'][:60]}...")


def test_step4():
    store = build_index()
    question = "What is served for lunch on Wednesday?"
    print(build_prompt(question, store.search(question)))


def test_step5():
    store = build_index()
    print(f"Indexed {len(store.items)} chunks. Ask me anything about Pixel Chai Labs!")
    print("(type 'quit' to exit)\n")
    while True:
        try:
            question = input("You: ").strip()
        except EOFError:
            break
        if question.lower() in {"quit", "exit", "q"}:
            break
        if not question:
            continue
        reply, results = answer(store, question)
        if not results:
            print("Bot:", reply, "\n")
            continue
        if reply is None:
            print("Bot: [offline mode - set SARVAM_API_KEY or LLM_BASE_URL for real answers]")
            print("Bot: Most relevant chunk ->", results[0][1]["text"])
        else:
            print("Bot:", reply)
        print("     sources:", ", ".join(f"{item['source']} ({score:.2f})" for score, item in results), "\n")


if __name__ == "__main__":
    tests = {"1": test_step1, "2": test_step2, "3": test_step3, "4": test_step4, "5": test_step5}
    step = sys.argv[1] if len(sys.argv) > 1 else "5"
    if step not in tests:
        sys.exit("Usage: python3 rag.py [1-5]")
    tests[step]()
