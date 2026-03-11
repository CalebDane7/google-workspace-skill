# Google Workspace Skill for Claude Code

**Every Google service. One CLI. Zero idle cost. God mode.**

A Claude Code skill that gives you instant, seamless access to 114+ Google Workspace tools plus Google Maps Places API — all through a single `gw` CLI wrapper and Python scripts. No MCP server. No persistent processes. No overhead.

## What You Get

| Service | Tools | Examples |
|---------|-------|---------|
| **Gmail** | 14 | Send, read, search, filter, label, attachments |
| **Google Drive** | 13 | Search, upload, download, share, permissions |
| **Google Docs** | 20 | Create, read, edit, import markdown, export PDF |
| **Google Sheets** | 12 | Create, read, write, format, conditional formatting |
| **Google Calendar** | 4 | Events, scheduling, free/busy |
| **Google Contacts** | 8 | Search, create, batch manage, groups |
| **Google Chat** | 6 | Spaces, messages, reactions |
| **Google Forms** | 6 | Create, responses, settings |
| **Google Slides** | 7 | Create, edit, thumbnails |
| **Apps Script** | 14 | Projects, versions, deployments, triggers |
| **Google Tasks** | 6 | Lists, tasks, management |
| **Custom Search** | 2 | Web search, image search |
| **Google Maps** | 3 scripts | Place search, details, nearby, lead generation |
| **Total** | **114+ tools** | |

## Why This Beats MCP

### The Comparison

| | MCP Server | This Skill |
|---|-----------|------------|
| **Context cost** | 5-10x token bloat per call (protocol round-trips) | **Direct CLI** — result only, no protocol overhead |
| **RAM** | 50-100MB per server, **per service** | **Zero** — runs on-demand, exits immediately |
| **Idle cost** | Node.js process always running | **Zero** — nothing running between calls |
| **Startup time** | Already running (at RAM cost) | **<1s** via `uvx` |
| **Tool count** | 5-20 per MCP server | **114 tools** in one CLI |
| **Google Maps** | Needs a *separate* MCP server (+100MB) | **Integrated** — same skill |
| **Auth** | OAuth server + token refresh daemon | **API key** for Maps, **cached OAuth** for Workspace |
| **Portability** | Tied to MCP runtime + JSON-RPC config | **Bash + Python** — works anywhere |
| **Failure mode** | Server crash = all tools down | **Per-call** — one failure doesn't affect others |
| **Updates** | Rebuild/restart server | **`uvx` auto-updates** on next run |
| **Multi-service** | Need N servers for N services | **One skill, one CLI** for everything |

### Context Window: The Hidden Cost Nobody Talks About

MCP uses JSON-RPC protocol. Every single tool call goes through this round-trip:

```
Claude → JSON-RPC request → MCP server → parse → execute → JSON-RPC response → Claude
```

Each round-trip adds **protocol envelope tokens** — the JSON-RPC wrapper, tool schemas, capability negotiation, and response framing. For a simple "search Gmail" call, MCP sends:
- The full tool schema (parameters, descriptions, types) — **200-500 tokens**
- The JSON-RPC request envelope — **50-100 tokens**
- The JSON-RPC response envelope — **50-100 tokens**
- Error handling and status fields — **30-50 tokens**

That's **300-750 extra tokens per call** just for the protocol. Over a session with 20 Google operations, that's **6,000-15,000 wasted tokens** — tokens that eat your context window and cost you money, delivering zero value.

**This skill**: Claude runs `gw --cli tool_name --args '{...}'` via Bash. The result comes back as plain text. No protocol. No envelope. No schema re-transmission. Just the data you asked for.

**Result: 5-10x less context consumption per Google operation.**

With a 200k context window, MCP's protocol overhead means you hit the wall faster. Every wasted token is a token that could have been your code, your conversation, your actual work. This skill keeps your context clean.

### RAM: Death by a Thousand Processes

Each MCP server is a Node.js process. Node.js has a baseline memory footprint of **50-100MB** just to exist. And here's the thing — you need a **separate MCP server for each service**:

| What you want | MCP approach | RAM cost |
|--------------|-------------|----------|
| Gmail + Drive + Sheets | Google Workspace MCP | ~80MB |
| Google Maps | Separate Maps MCP | ~70MB |
| Calendar + Contacts | Maybe another MCP, or hope the first covers it | ~70MB |
| **Total** | **2-3 Node.js processes** | **150-220MB** |

And they're running **all the time** — not just when you need them. That's 150-220MB of RAM permanently consumed, whether you're checking email or doing something completely unrelated to Google.

**This skill**: `gw` spawns a Python process, runs your command in <1 second, and exits. Between calls: **0 bytes of RAM**. Zero. Your machine stays clean.

### More Reasons This Wins

**No config file hell.** MCP requires `mcp.json` or `claude_desktop_config.json` with precise server paths, environment variables, and command arrays. One wrong path = silent failure. This skill is a bash wrapper — if `gw --help` works, everything works.

**No version conflicts.** MCP servers are Node.js packages with dependency trees. Update one, break another. `uvx` runs each tool in an isolated virtual environment — no conflicts, ever.

**No debugging black boxes.** When an MCP server fails, you're debugging JSON-RPC over stdio, server logs, transport layers. When `gw` fails, you run the same command in your terminal and see the error directly.

**114 tools, one entry point.** Most MCP servers cover 5-20 tools for a single service. Want all of Google? You need 3-5 different MCP servers, each with their own config, auth, and failure modes. This skill: one CLI, every Google service, including Maps.

## Installation

### 1. Install the runtime

```bash
# Install uv (Python package runner)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Verify
uvx workspace-mcp --help
```

### 2. Create the `gw` wrapper

```bash
mkdir -p ~/.local/bin
cat > ~/.local/bin/gw << 'EOF'
#!/usr/bin/env bash
set -euo pipefail
ENV_FILE="$HOME/.config/google-workspace-cli/env"
if [[ ! -f "$ENV_FILE" ]]; then
    echo "Error: $ENV_FILE not found" >&2
    exit 1
fi
set -a
source "$ENV_FILE"
set +a
export WORKSPACE_MCP_PORT=8888
exec uvx workspace-mcp --cli "$@"
EOF
chmod +x ~/.local/bin/gw
```

### 3. Set up Google Cloud OAuth

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create or select a project
3. Go to **APIs & Services > Credentials**
4. Create an **OAuth 2.0 Client ID** (Desktop app)
5. Save credentials:

```bash
mkdir -p ~/.config/google-workspace-cli
cat > ~/.config/google-workspace-cli/env << 'EOF'
GOOGLE_OAUTH_CLIENT_ID=your-client-id.apps.googleusercontent.com
GOOGLE_OAUTH_CLIENT_SECRET=your-client-secret
EOF
```

### 4. Enable Google APIs

In Cloud Console > APIs & Services > Library, enable:
- Gmail API, Drive API, Docs API, Sheets API, Calendar API
- People API, Chat API, Forms API, Slides API, Apps Script API, Tasks API
- Places API (for Google Maps scripts)

### 5. Authenticate

```bash
gw --cli start_google_auth --args '{"user_google_email": "your@gmail.com"}'
```

### 6. Set up Google Maps (optional)

```bash
# Save your Places API key
mkdir -p ~/.config/google-maps
echo "YOUR_API_KEY" > ~/.config/google-maps/api-key

# Copy scripts
mkdir -p ~/.claude/skills/google-workspace-cli/scripts
cp scripts/google_maps.py ~/.claude/skills/google-workspace-cli/scripts/
cp scripts/bali_leads.py ~/.claude/skills/google-workspace-cli/scripts/
```

### 7. Install the skill

```bash
cp SKILL.md ~/.claude/skills/google-workspace-cli.md
```

## Usage

### Gmail

```bash
# Search unread emails
gw --cli search_gmail_messages --args '{"user_google_email": "you@gmail.com", "query": "is:unread", "page_size": 10}'

# Send an email
gw --cli send_gmail_message --args '{"user_google_email": "you@gmail.com", "to": "someone@example.com", "subject": "Hello", "body": "Message here"}'
```

### Google Sheets

```bash
# Create a spreadsheet
gw --cli create_spreadsheet --args '{"user_google_email": "you@gmail.com", "title": "My Data"}'

# Write data
gw --cli modify_sheet_values --args '{"user_google_email": "you@gmail.com", "spreadsheet_id": "ID", "range": "Sheet1!A1", "values": [["Name", "Score"], ["Alice", "95"]]}'
```

### Google Maps

```bash
# Search for businesses
python3 scripts/google_maps.py search "restaurants in Canggu Bali" --limit 60

# Get details with website/phone
python3 scripts/google_maps.py search "hotels in Seminyak" --details --csv

# Find businesses WITHOUT websites (lead gen gold)
python3 scripts/google_maps.py search "spa Ubud" --details --no-website-only --csv

# Full lead generation pipeline
python3 scripts/bali_leads.py --output leads.csv --sheets "My Leads" --verbose
```

### In Claude Code

Once the skill is installed, just talk naturally:

- *"Check my email"* → triggers Gmail tools
- *"Create a spreadsheet with this data"* → triggers Sheets tools
- *"Find restaurants in Bali without websites"* → triggers Maps scripts
- *"Send an email to john@example.com"* → triggers Gmail send

The skill file tells Claude exactly which tool to use and how to call it. No ambiguity. No fumbling.

## Google Maps Lead Generator

The `bali_leads.py` script is a complete pipeline for finding businesses that need websites:

1. **SEARCH** — Scans 10 areas x 10 categories across Bali (100+ queries)
2. **DEDUP** — Removes duplicates by place_id (~10,000 → ~2,000 unique)
3. **ENRICH** — Fetches website/phone/photos for top businesses via Place Details API
4. **FILTER** — Keeps only businesses without websites that are operational
5. **SCORE** — Priority 0-100 based on reviews, rating, photos, phone, category
6. **OUTPUT** — CSV file + optional Google Sheets upload

### Priority Scoring

| Factor | Points | Logic |
|--------|--------|-------|
| Reviews | 0-40 | 500+ = 40, 200+ = 32, 100+ = 24, 50+ = 18, 20+ = 12, 10+ = 6 |
| Rating | 0-25 | 4.5+ = 25, 4.0+ = 20, 3.5+ = 12, 3.0+ = 6 |
| Photos | 0-15 | 5+ = 15, 1+ = 8 |
| Phone | 0-10 | Has phone = 10 |
| Category | 0-13 | Hotels 1.3x, Wedding 1.25x, Spa 1.2x, Tour 1.15x |

### Cost

~$23 for a full run (180 text searches + 1,000 detail lookups). Well within Google's $300 free credit for new accounts.

## Architecture

```
You say something about Google
        ↓
Claude Code loads this skill (SKILL.md)
        ↓
Skill tells Claude the exact tool + syntax
        ↓
gw → uvx workspace-mcp → Google API → result
        ↓
Claude reads the result and responds
```

No server. No daemon. No socket. No config file to manage. Just a bash script that sources env vars and runs a Python package.

## License

MIT
