# Step 0: Setup, from a fresh laptop to working code 🧰

> **TechFest 2026 · IIT Bombay** · Workshop by [Vinayak Gavariya](https://github.com/vinayakgavariya)
>
> ⏱️ ~10 minutes · do this **before** the workshop if you can (the venue WiFi will thank you)

This page gets you from nothing to a working copy of the workshop on your own
laptop. Follow it top to bottom. Every step ends with a check that tells you it worked.

## Pick your path

| | Path | Good for |
|---|---|---|
| **A** | 💻 **Install on your laptop** (steps 1 to 9 below) | Everyone who can install Python. Needed to plug your MCP server into Claude Desktop / Cursor in Part 2, Step 6. |
| **B** | 🌐 **[No install: GitHub Codespaces](#option-b-no-install-github-codespaces)** | Can't install Python (college laptop, no admin rights, setup failed). Runs in your browser; all you need is a free GitHub account. |

Not sure? Try A. If anything goes wrong, switch to B. It takes 2 minutes.

---

## 1. Open a terminal

| Your OS | How |
|---|---|
| **macOS** | Press `Cmd + Space`, type **Terminal**, press Enter |
| **Windows** | Press the Windows key, type **PowerShell**, press Enter |
| **Linux** | Press `Ctrl + Alt + T` |

You'll type every command on this page into that window and press Enter.

> 🪟 **Windows users, read this once:** everywhere the guides say `python3`,
> type `python` instead (or `py` if `python` doesn't work). Everything else is the same.

## 2. Install Python 3.8 or newer

**Check if you already have it:**

```bash
python3 --version
```

(Windows: `python --version`)

✅ If you see `Python 3.8` or anything higher (`3.10.12`, `3.12.4`, ...), skip to step 3.

❌ If you see `command not found`, a version below 3.8, or Windows opens the Microsoft Store, install it:

| Your OS | How to install |
|---|---|
| **macOS** | Download the installer from [python.org/downloads](https://www.python.org/downloads/) and run it. (Or `brew install python` if you use Homebrew.) |
| **Windows** | Download the installer from [python.org/downloads](https://www.python.org/downloads/). On the first screen, **tick "Add python.exe to PATH"** before clicking Install. (Or run `winget install Python.Python.3.12`.) |
| **Ubuntu / Debian** | `sudo apt update && sudo apt install -y python3` |
| **Fedora** | `sudo dnf install -y python3` |

Then **close the terminal, open a new one**, and run the version check again.

## 3. Install git (or skip it)

git is how you'll download the code. Check:

```bash
git --version
```

✅ If you see `git version 2.x`, skip to step 4.

❌ If not, install it:

| Your OS | How to install |
|---|---|
| **macOS** | Run `xcode-select --install` and click Install in the popup |
| **Windows** | Download from [git-scm.com/download/win](https://git-scm.com/download/win) and keep the default options (or run `winget install Git.Git`) |
| **Ubuntu / Debian** | `sudo apt install -y git` |
| **Fedora** | `sudo dnf install -y git` |

Close and reopen the terminal after installing.

> 🙅 **Don't want git?** Open
> [github.com/vinayakgavariya/techfest-2026-iitb-workshop](https://github.com/vinayakgavariya/techfest-2026-iitb-workshop),
> click the green **Code** button, then **Download ZIP**, and unzip it on your Desktop.
> The folder will be called `techfest-2026-iitb-workshop-main`. Rename it to
> `techfest-2026-iitb-workshop` and jump to step 5.

## 4. Download the workshop code

Go to a folder you can find later, like your Desktop:

```bash
cd ~/Desktop
```

(Windows PowerShell: `cd $HOME\Desktop`. If your Desktop is synced to OneDrive and that fails, try `cd $HOME\OneDrive\Desktop`.)

Then download (clone) the repo and go into it:

```bash
git clone https://github.com/vinayakgavariya/techfest-2026-iitb-workshop.git
cd techfest-2026-iitb-workshop
```

**Check:** list the files with `ls` (Windows CMD: `dir`). You should see:

```
01-rag-from-scratch  02-mcp-from-scratch  03-first-agent-from-scratch  LICENSE  README.md  SETUP.md  handouts
```

## 5. Check that everything works

Run the **finished** version of Part 1. This is the answer key, so it works
even before you've written any code, and it needs no internet and no API key:

```bash
cd 01-rag-from-scratch
python3 checkpoints/step5_generation.py
```

At the `You:` prompt type `How many casual leaves do I get?` and press Enter. You should see:

```
Indexed 17 chunks. Ask me anything about Pixel Chai Labs!
(type 'quit' to exit)

You: How many casual leaves do I get?
Bot: [offline mode - set SARVAM_API_KEY or LLM_BASE_URL for real answers]
Bot: Most relevant chunk -> Pixel Chai Labs - Leave Policy Every full-time employee at Pixel Chai Labs gets 24 casual leaves per calendar year. ...
     sources: leave_policy.txt (0.65), leave_policy.txt (0.41), leave_policy.txt (0.37)
```

Type `quit` to exit, then go back to the top folder:

```bash
cd ..
```

🎉 **If you saw "24 casual leaves", your setup works.** Everything below is optional.

## 6. Open the code in an editor

Any editor works. Open the whole `techfest-2026-iitb-workshop` folder in it,
so you can see every part.

- **VS Code** ([code.visualstudio.com](https://code.visualstudio.com)): **File → Open Folder…**, or run `code .` from the terminal while you're in the folder.
- **PyCharm**, **Sublime Text**, **vim**, **Notepad++**: all fine.

Keep the terminal open next to the editor. You'll edit in one and run in the other.

## 7. (Optional) Connect a real LLM

Every part works **offline**, with a stand-in for the LLM. To get real answers,
pick **one** of these:

**Option A: Sarvam AI.** Get a key at
[indus.sarvam.ai/key-management](https://indus.sarvam.ai/key-management), then set it in your terminal:

| Your terminal | Command |
|---|---|
| macOS / Linux | `export SARVAM_API_KEY=your_key_here` |
| Windows PowerShell | `$env:SARVAM_API_KEY="your_key_here"` |
| Windows CMD | `set SARVAM_API_KEY=your_key_here` |

**Option B: Ollama (runs on your laptop, no key).** Install from
[ollama.com](https://ollama.com), then:

```bash
ollama pull llama3.2
```

and set `LLM_BASE_URL` the same way as above, to `http://localhost:11434/v1`
(macOS/Linux: `export LLM_BASE_URL=http://localhost:11434/v1`).
The model download is about 2 GB, so do this **at home**, not on the venue WiFi.

**Check:** run step 5 again. The `[offline mode ...]` line should be gone and the bot should answer in its own words.

> ⚠️ A variable set this way only lasts in **that terminal window**. If you open a
> new terminal, set it again. And never paste your key into code you push to GitHub.

## 8. (Optional) Install `pypdf` for the PDF step

Only Part 1's optional Step 6 needs a package:

```bash
python3 -m pip install pypdf
```

(Windows: `python -m pip install pypdf`)

If you get an **`externally-managed-environment`** error (common with Homebrew
Python and newer Ubuntu), make a virtual environment in the repo folder first:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install pypdf
```

(Windows: `python -m venv .venv`, then `.venv\Scripts\Activate.ps1`, then `python -m pip install pypdf`.)
Run `source .venv/bin/activate` (or the Windows equivalent) again in every new terminal.

## 9. (Optional) An MCP app for Part 2

The last step of Part 2 plugs your server into a real AI app. If you want to
try it, install one of
[Claude Desktop](https://claude.ai/download),
[Claude Code](https://docs.anthropic.com/en/docs/claude-code),
[Cursor](https://cursor.com) or
[VS Code](https://code.visualstudio.com) beforehand.

## Option B: No install, GitHub Codespaces

A **codespace** is VS Code running in your browser, on a computer in the cloud
that already has Python (and `pypdf`) set up for this workshop. Nothing to install.

1. **Get a GitHub account** at [github.com/signup](https://github.com/signup) if you don't have one (free; do this before the workshop).
2. Click this button, then **Create codespace**:

   [![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/vinayakgavariya/techfest-2026-iitb-workshop?quickstart=1)

3. Wait 1 to 2 minutes. VS Code opens in your browser with `rag.py` already open.
4. Find the **terminal** at the bottom (if it's hidden: menu ☰ → **Terminal → New Terminal**). It starts in the
   `techfest-2026-iitb-workshop` folder, so `python3` works right away.
5. Run the same check as step 5 above:

   ```bash
   cd 01-rag-from-scratch
   python3 checkpoints/step5_generation.py
   ```

   Type `How many casual leaves do I get?` and look for **24 casual leaves**. 🎉

From here, follow the guides exactly as written: edit files in the browser editor,
run commands in the browser terminal. A few differences from a laptop:

| Topic | In a codespace |
|---|---|
| **API key** | Set it in the codespace terminal, same as on a laptop: `export SARVAM_API_KEY=your_key_here`. To have it in every new terminal, add it once as a [Codespaces secret](https://github.com/settings/codespaces) named `SARVAM_API_KEY`, give it access to this repo, then reload the codespace. |
| **Ollama** | Not available (it runs on your own laptop). Use Sarvam, another hosted API, or offline mode. |
| **Part 2, Step 6** (Claude Desktop / Cursor) | Those apps run on your laptop and can't reach a server in the cloud. Watch the instructor's demo for this step, or try it later on your own laptop. |
| **Saving your work** | Files save inside the codespace and are still there when you come back: open [github.com/codespaces](https://github.com/codespaces) and click it. |
| **Free hours** | Personal GitHub accounts get a monthly free quota of Codespaces hours, plenty for this workshop. The codespace stops by itself after 30 idle minutes; stop or delete it from [github.com/codespaces](https://github.com/codespaces) when you're done. |

---

## 🔁 Handy during the workshop

| I want to... | Run this (from the repo folder) |
|---|---|
| Get the latest version of the repo | `git pull` |
| Undo all my changes to one file and start that file over | `git checkout -- 01-rag-from-scratch/rag.py` |
| Skip a step I didn't finish | Just move on. Each unfinished function's *skip-ahead* line runs the finished version for you. |
| Check which folder I'm in | `pwd` (Windows CMD: `cd`) |

## ❓ Setup troubleshooting

| Problem | Fix |
|---|---|
| `python3: command not found` on Windows | Use `python` or `py` instead. If neither works, reinstall Python and tick **"Add python.exe to PATH"**. |
| Typing `python` opens the Microsoft Store | Install from python.org (step 2), then open a new terminal. |
| `git: command not found` | Install git (step 3) and open a new terminal, or use **Download ZIP**. |
| `fatal: destination path 'techfest-2026-iitb-workshop' already exists` | You already cloned it. Just `cd techfest-2026-iitb-workshop`, then `git pull`. |
| `Permission denied (publickey)` | You used an `git@github.com:` address. Use the `https://` one from step 4. |
| `can't open file '.../checkpoints/step5_generation.py'` or `No such file or directory` | You're in the wrong folder. Run `pwd` and `cd` into `techfest-2026-iitb-workshop/01-rag-from-scratch`. |
| `Indexed 0 chunks` in step 5 | Same thing: run it from **inside** `01-rag-from-scratch`, not from the top folder. |
| `SSL: CERTIFICATE_VERIFY_FAILED` on macOS (with an API key) | Run `/Applications/Python\ 3.x/Install\ Certificates.command` (use your version number). |
| Nothing works and the workshop is starting | Switch to **[Option B: Codespaces](#option-b-no-install-github-codespaces)**. It only needs a browser. |
| `SyntaxError` the moment you run anything | Your Python is too old. Check `python3 --version` and install 3.8+ (step 2). |

---

✅ **All set?** Start with **[Part 1: RAG from Scratch →](01-rag-from-scratch)**
