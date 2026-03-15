---
name: google-workspace-cli
description: Use when doing ANYTHING with Google services - Gmail, Drive, Docs, Sheets, Calendar, Contacts, Chat, Forms, Slides, Scripts, Tasks, Custom Search, Google Maps business lookup. Actions - send email, read email, search inbox, create doc, edit doc, read spreadsheet, write spreadsheet, manage calendar, search drive, create presentation, manage contacts, search google, google maps, find businesses. Triggers - /google, /gmail, /gdrive, /gsheets, /gcal, email, spreadsheet, document, calendar, contacts, google search, google maps, business search.
---

# Google Workspace CLI (`gw`)

Direct bash CLI for 114 Google Workspace tools. Zero idle cost — runs on-demand via `uvx`.

## Architecture

```
gw (bash wrapper) → sources env vars → uvx workspace-mcp --cli <tool> --args '{...}'
```

- **Binary**: `~/.local/bin/gw`
- **Env file**: `~/.config/google-workspace-cli/env` (OAuth client ID + secret + optional PSE keys)
- **Credentials**: `~/.google_workspace_mcp/credentials/<email>.json` (OAuth tokens per account)
- **Accounts configured**: `calebdanemusic@gmail.com`, `ereboracrew@gmail.com`

## Usage Pattern

```bash
# Get help for any tool
gw --cli <tool_name> --help

# Run a tool
gw --cli <tool_name> --args '{"user_google_email": "calebdanemusic@gmail.com", "param": "value"}'

# List all 114 tools
gw --help
```

**CRITICAL**: Every tool requires `user_google_email` as the first parameter. Use `calebdanemusic@gmail.com` (personal) or `ereboracrew@gmail.com` (business).

## API Data Caching — MANDATORY

**NEVER re-run API calls when cached data exists.** Every API response costs money.

Rules:
1. **Save ALL raw data to disk immediately** — every API response gets written to a JSON file in `/tmp/` or a project-specific cache dir before any processing
2. **Save intermediate results after each logical batch** (e.g., after each area/category search completes, not just at the end)
3. **Check for cached data FIRST** — before making ANY API call, check if a cache file exists from a previous run. Load and reuse it
4. **Never filter before saving** — save the FULL unfiltered API response, then filter in a separate step. Filtering can always be re-done; API calls cannot
5. **Progress files are mandatory** for multi-step pipelines — use `.progress.json` files so interrupted runs can resume without re-fetching
6. **Cache file naming convention**: `/tmp/{project}_{step}_{timestamp}.json` (e.g., `/tmp/bali_leads_textsearch_20260315.json`)

Example pattern:
```python
cache_file = Path(f"/tmp/{project}_raw_data.json")
if cache_file.exists():
    data = json.loads(cache_file.read_text())  # Reuse cached
else:
    data = api_call(...)  # Only fetch if no cache
    cache_file.write_text(json.dumps(data))  # Save immediately
```

## Parameter Naming Conventions

These differ from what you'd expect — getting them wrong causes silent failures:
- Use `page_size` not `max_results`
- Use `service_name` not `tool_name`
- `user_google_email` selects which account to use
- Check `gw --cli <tool> --help` when unsure

---

## All Tools by Service

### Gmail (14 tools)

| Tool | Purpose |
|------|---------|
| `search_gmail_messages` | Search inbox with Gmail query syntax (`from:`, `to:`, `subject:`, `is:unread`, `has:attachment`, etc.) |
| `get_gmail_message_content` | Get full message by ID (subject, sender, body, attachments list) |
| `get_gmail_messages_content_batch` | Get multiple messages in one call |
| `get_gmail_thread_content` | Get entire conversation thread |
| `get_gmail_threads_content_batch` | Get multiple threads in one call |
| `get_gmail_attachment_content` | Download email attachment to local disk |
| `send_gmail_message` | Send email (new or reply). Supports CC, BCC, HTML body, `thread_id` for replies |
| `draft_gmail_message` | Create draft email |
| `modify_gmail_message_labels` | Add/remove labels from a message |
| `batch_modify_gmail_message_labels` | Bulk label changes on multiple messages |
| `list_gmail_labels` | List all labels in account |
| `manage_gmail_label` | Create, update, or delete labels |
| `list_gmail_filters` | List all inbox filters |
| `manage_gmail_filter` | Create or delete inbox filters |

```bash
# Search for unread emails
gw --cli search_gmail_messages --args '{"user_google_email": "calebdanemusic@gmail.com", "query": "is:unread", "page_size": 10}'

# Read a specific email
gw --cli get_gmail_message_content --args '{"user_google_email": "calebdanemusic@gmail.com", "message_id": "MSG_ID"}'

# Send an email
gw --cli send_gmail_message --args '{"user_google_email": "calebdanemusic@gmail.com", "to": "recipient@example.com", "subject": "Hello", "body": "Message body here"}'

# Reply to a thread
gw --cli send_gmail_message --args '{"user_google_email": "calebdanemusic@gmail.com", "to": "recipient@example.com", "subject": "Re: Original Subject", "body": "Reply text", "thread_id": "THREAD_ID"}'

# Download attachment
gw --cli get_gmail_attachment_content --args '{"user_google_email": "calebdanemusic@gmail.com", "message_id": "MSG_ID", "attachment_id": "ATT_ID"}'
```

### Google Drive (13 tools)

| Tool | Purpose |
|------|---------|
| `search_drive_files` | Search files/folders by name, type, parent folder |
| `list_drive_items` | List files/folders, supports shared drives |
| `create_drive_file` | Create a new file (supports shared drives) |
| `create_drive_folder` | Create a new folder |
| `copy_drive_file` | Copy an existing file |
| `update_drive_file` | Update file metadata/properties |
| `get_drive_file_content` | Get file content by ID (supports multiple formats) |
| `get_drive_file_download_url` | Download file to local disk |
| `get_drive_file_permissions` | Get sharing/permissions info |
| `get_drive_shareable_link` | Get shareable link for file/folder |
| `set_drive_file_permissions` | Set sharing settings and link sharing |
| `manage_drive_access` | Manage file/folder access permissions |
| `check_drive_file_public_access` | Check if file has public link sharing enabled |

```bash
# Search Drive files
gw --cli search_drive_files --args '{"user_google_email": "calebdanemusic@gmail.com", "query": "name contains \"report\" and mimeType = \"application/pdf\""}'

# Download a file
gw --cli get_drive_file_download_url --args '{"user_google_email": "calebdanemusic@gmail.com", "file_id": "FILE_ID"}'

# Share a file (action="grant", share_with=email, share_type defaults to "user")
gw --cli manage_drive_access --args '{"user_google_email": "calebdanemusic@gmail.com", "file_id": "FILE_ID", "action": "grant", "share_with": "someone@gmail.com", "role": "reader"}'
```

### Google Docs (20 tools)

| Tool | Purpose |
|------|---------|
| `create_doc` | Create new Google Doc with optional initial content |
| `search_docs` | Search Docs by name via Drive API |
| `get_doc_content` | Get raw doc content by ID |
| `get_doc_as_markdown` | Get doc as clean Markdown (preferred for reading) |
| `inspect_doc_structure` | Find safe insertion points, understand structure |
| `modify_doc_text` | Insert/replace text, apply formatting |
| `find_and_replace_doc` | Find and replace throughout entire doc |
| `insert_doc_elements` | Insert tables, lists, page breaks |
| `insert_doc_image` | Insert image from Drive or URL |
| `insert_doc_tab` | Add new tab to doc |
| `update_doc_tab` | Rename a tab |
| `delete_doc_tab` | Delete a tab |
| `update_doc_headers_footers` | Update headers/footers |
| `update_paragraph_style` | Paragraph formatting, heading styles, list formatting |
| `batch_update_doc` | Multiple operations in one atomic update |
| `list_docs_in_folder` | List Docs in a Drive folder |
| `list_document_comments` | List all doc comments |
| `manage_document_comment` | Add/resolve/delete comments |
| `import_to_google_doc` | Import Markdown/DOCX/TXT/HTML/RTF/ODT into Google Docs |
| `export_doc_to_pdf` | Export Doc to PDF and save to Drive |

```bash
# Read doc as markdown
gw --cli get_doc_as_markdown --args '{"user_google_email": "calebdanemusic@gmail.com", "document_id": "DOC_ID"}'

# Create new doc with content
gw --cli create_doc --args '{"user_google_email": "calebdanemusic@gmail.com", "title": "My Document", "content": "Initial content here"}'

# Import a local markdown file to Google Docs
gw --cli import_to_google_doc --args '{"user_google_email": "calebdanemusic@gmail.com", "file_path": "/path/to/file.md", "title": "Imported Doc"}'
```

### Google Sheets (12 tools)

| Tool | Purpose |
|------|---------|
| `create_spreadsheet` | Create new spreadsheet |
| `create_sheet` | Create new sheet tab within spreadsheet |
| `get_spreadsheet_info` | Get spreadsheet info including all sheet names |
| `read_sheet_values` | Read values from a range (e.g., `Sheet1!A1:Z100`) |
| `modify_sheet_values` | Write, append, or clear values in a range |
| `format_sheet_range` | Apply formatting (colors, number formats, text wrapping) |
| `manage_conditional_formatting` | Add, update, delete conditional formatting rules |
| `create_table_with_data` | Create table and populate in one operation |
| `debug_table_structure` | Debug tables that don't work as expected |
| `list_spreadsheets` | List spreadsheets from Drive |
| `list_spreadsheet_comments` | List all comments |
| `manage_spreadsheet_comment` | Add/resolve/delete comments |

**CRITICAL: All Sheets tools use `range_name` NOT `range`. Wrong name silently fails — no error, no data written. ALWAYS read back after writing to verify.**

```bash
# Create a new spreadsheet
gw --cli create_spreadsheet --args '{"user_google_email": "calebdanemusic@gmail.com", "title": "Business Leads"}'

# Write data to spreadsheet (NOTE: range_name, NOT range)
gw --cli modify_sheet_values --args '{"user_google_email": "calebdanemusic@gmail.com", "spreadsheet_id": "SHEET_ID", "range_name": "Sheet1!A1", "values": [["Name", "Phone", "Website", "Reviews"], ["Business 1", "+62812345", "none", "500"]]}'

# ALWAYS verify after writing — read back a few rows
gw --cli read_sheet_values --args '{"user_google_email": "calebdanemusic@gmail.com", "spreadsheet_id": "SHEET_ID", "range_name": "Sheet1!A1:D3"}'

# Read data from spreadsheet
gw --cli read_sheet_values --args '{"user_google_email": "calebdanemusic@gmail.com", "spreadsheet_id": "SHEET_ID", "range_name": "Sheet1!A1:D100"}'

# Format a range
gw --cli format_sheet_range --args '{"user_google_email": "calebdanemusic@gmail.com", "spreadsheet_id": "SHEET_ID", "range_name": "Sheet1!A1:D1", "bold": true, "background_color": "#4285f4", "text_color": "#ffffff"}'
```

### Google Calendar (4 tools)

| Tool | Purpose |
|------|---------|
| `list_calendars` | List all accessible calendars |
| `get_events` | Get events (single event or date range) |
| `manage_event` | Create, update, or delete events |
| `query_freebusy` | Check free/busy status for calendars |

```bash
# List today's events
gw --cli get_events --args '{"user_google_email": "calebdanemusic@gmail.com", "calendar_id": "primary", "time_min": "2026-03-11T00:00:00Z", "time_max": "2026-03-12T00:00:00Z"}'

# Create an event
gw --cli manage_event --args '{"user_google_email": "calebdanemusic@gmail.com", "action": "create", "calendar_id": "primary", "summary": "Meeting with client", "start_time": "2026-03-12T10:00:00+08:00", "end_time": "2026-03-12T11:00:00+08:00", "description": "Discuss project scope"}'
```

### Google Contacts (8 tools)

| Tool | Purpose |
|------|---------|
| `list_contacts` | List all contacts |
| `search_contacts` | Search by name, email, phone |
| `get_contact` | Get detailed contact info |
| `manage_contact` | Create, update, or delete a contact |
| `manage_contacts_batch` | Batch create/update/delete contacts |
| `list_contact_groups` | List contact groups (labels) |
| `get_contact_group` | Get group details and members |
| `manage_contact_group` | Create, update, delete groups; modify members |

```bash
# Search contacts
gw --cli search_contacts --args '{"user_google_email": "calebdanemusic@gmail.com", "query": "John"}'

# Create a contact
gw --cli manage_contact --args '{"user_google_email": "calebdanemusic@gmail.com", "action": "create", "given_name": "John", "family_name": "Doe", "email": "john@example.com", "phone": "+628123456789"}'
```

### Google Chat (6 tools)

| Tool | Purpose |
|------|---------|
| `list_spaces` | List Chat spaces (rooms and DMs) |
| `get_messages` | Get messages from a Chat space |
| `search_messages` | Search messages by text content |
| `send_message` | Send message to a Chat space |
| `create_reaction` | Add emoji reaction to a message |
| `download_chat_attachment` | Download Chat attachment to disk |

### Google Forms (6 tools)

| Tool | Purpose |
|------|---------|
| `create_form` | Create new form |
| `get_form` | Get form details and questions |
| `list_form_responses` | List all form responses |
| `get_form_response` | Get a single response |
| `batch_update_form` | Batch update form structure |
| `set_publish_settings` | Update form publish settings |

### Google Slides (7 tools)

| Tool | Purpose |
|------|---------|
| `create_presentation` | Create new presentation |
| `get_presentation` | Get presentation details |
| `get_page` | Get specific slide details |
| `get_page_thumbnail` | Generate slide thumbnail URL |
| `batch_update_presentation` | Batch update presentation |
| `list_presentation_comments` | List comments |
| `manage_presentation_comment` | Manage comments |

### Google Apps Script (14 tools)

| Tool | Purpose |
|------|---------|
| `create_script_project` | Create new script project |
| `get_script_project` | Get project details and source files |
| `get_script_content` | Get specific file content |
| `update_script_content` | Update or create files in project |
| `delete_script_project` | Delete project |
| `list_script_projects` | List accessible projects |
| `run_script_function` | Execute a function in deployed script |
| `list_script_processes` | List recent execution processes |
| `create_version` | Create immutable version |
| `get_version` | Get version details |
| `list_versions` | List all versions |
| `list_deployments` | List deployments |
| `manage_deployment` | Create, update, delete deployments |
| `generate_trigger_code` | Generate trigger code |

### Google Tasks (6 tools)

| Tool | Purpose |
|------|---------|
| `list_task_lists` | List all task lists |
| `get_task_list` | Get task list details |
| `manage_task_list` | Create, update, delete, clear task lists |
| `list_tasks` | List tasks in a task list |
| `get_task` | Get task details |
| `manage_task` | Create, update, delete, move tasks |

### Google Custom Search (2 tools)

| Tool | Purpose |
|------|---------|
| `search_custom` | Search using Google Custom Search JSON API |
| `get_search_engine_info` | Get Programmable Search Engine metadata |

**REQUIRES** `GOOGLE_PSE_API_KEY` and `GOOGLE_PSE_ENGINE_ID` in `~/.config/google-workspace-cli/env`. See Setup section below if not configured.

```bash
# General web search
gw --cli search_custom --args '{"user_google_email": "calebdanemusic@gmail.com", "q": "search query", "num": 10}'

# Search a specific site (e.g., Google Maps for businesses)
gw --cli search_custom --args '{"user_google_email": "calebdanemusic@gmail.com", "q": "Bali restaurant reviews", "site_search": "google.com/maps", "site_search_filter": "i"}'

# Restrict results by date (past 3 months)
gw --cli search_custom --args '{"user_google_email": "calebdanemusic@gmail.com", "q": "query", "date_restrict": "m3"}'

# Search only specific sites
gw --cli search_custom --args '{"user_google_email": "calebdanemusic@gmail.com", "q": "query", "sites": ["example.com", "docs.example.com"]}'

# Image search
gw --cli search_custom --args '{"user_google_email": "calebdanemusic@gmail.com", "q": "bali sunset", "search_type": "image"}'
```

### Auth (1 tool)

| Tool | Purpose |
|------|---------|
| `start_google_auth` | Manually initiate OAuth authentication flow |

---

## Google Maps Places API (Direct — API key auth)

**PRIMARY METHOD: Python scripts** (fast, structured, scriptable)

**Scripts**: `~/.claude/skills/google-workspace-cli/scripts/`
**API Key**: `~/.config/google-maps/api-key`

| Script | Purpose |
|--------|---------|
| `google_maps.py` | Search places, get details, nearby search |
| `bali_leads.py` | Lead gen pipeline — find businesses without websites |

### Quick Commands

```bash
# Search for businesses (returns JSON)
python3 ~/.claude/skills/google-workspace-cli/scripts/google_maps.py search "restaurants in Canggu Bali" --limit 60

# Search with full details (website, phone) as CSV
python3 ~/.claude/skills/google-workspace-cli/scripts/google_maps.py search "hotels in Seminyak" --details --csv

# Only businesses WITHOUT websites
python3 ~/.claude/skills/google-workspace-cli/scripts/google_maps.py search "spa Ubud" --details --no-website-only --csv

# Get details for a specific place
python3 ~/.claude/skills/google-workspace-cli/scripts/google_maps.py details PLACE_ID

# Nearby search by coordinates
python3 ~/.claude/skills/google-workspace-cli/scripts/google_maps.py nearby -8.6478,115.1385 --radius 5000 --type restaurant

# Run full Bali lead gen pipeline (all areas, all categories, output to CSV + Google Sheets)
python3 ~/.claude/skills/google-workspace-cli/scripts/bali_leads.py --output /tmp/bali-leads.csv --sheets "Bali Web Design Leads" --verbose
```

### FALLBACK: Agent-browser (when API is unavailable)

```bash
start-chrome-debug
agent-browser open "https://www.google.com/maps/search/Bali+hotel+popular+reviews" && agent-browser wait --load networkidle && sleep 2 && agent-browser snapshot -i --compact
agent-browser click @eN && agent-browser wait --load networkidle && agent-browser snapshot -i --compact
```

---

## Setup Instructions (For New Claude Instances)

Follow these steps to set up the Google Workspace CLI from scratch.

### Prerequisites: Agent Browser

Several setup steps require browser automation to navigate Google Cloud Console. If agent-browser is not installed:

```bash
# Check if agent-browser exists
which agent-browser

# If not found, install from GitHub:
# Source: https://github.com/vercel-labs/agent-browser
# Follow the install instructions in the repo README
# Also download the agent-browser skill to ~/.claude/skills/agent-browser/SKILL.md
```

The agent-browser skill contains full usage instructions. You need it to automate getting API keys from Google Cloud Console.

### Step 1: Install the runtime

```bash
# Install uv (Python package runner) if not present
curl -LsSf https://astral.sh/uv/install.sh | sh

# Verify workspace-mcp is available via uvx
uvx workspace-mcp --help
```

### Step 2: Create the `gw` wrapper script

```bash
mkdir -p ~/.local/bin
cat > ~/.local/bin/gw << 'GWEOF'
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
GWEOF
chmod +x ~/.local/bin/gw
```

### Step 3: Create Google Cloud OAuth credentials

1. Go to https://console.cloud.google.com/
2. Create a new project (or select existing)
3. Go to APIs & Services > Credentials
4. Click "Create Credentials" > "OAuth 2.0 Client ID"
5. Choose "Desktop app" as application type
6. Copy the Client ID and Client Secret

```bash
mkdir -p ~/.config/google-workspace-cli
cat > ~/.config/google-workspace-cli/env << 'EOF'
GOOGLE_OAUTH_CLIENT_ID=your-client-id.apps.googleusercontent.com
GOOGLE_OAUTH_CLIENT_SECRET=your-client-secret
EOF
```

### Step 4: Enable required Google APIs

In Google Cloud Console > APIs & Services > Library, enable:
- Gmail API
- Google Drive API
- Google Docs API
- Google Sheets API
- Google Calendar API
- People API (for Contacts)
- Google Chat API
- Google Forms API
- Google Slides API
- Apps Script API
- Tasks API
- Custom Search JSON API (for `search_custom`)

### Step 5: Authenticate your Google account(s)

```bash
gw --cli start_google_auth --args '{"user_google_email": "your@gmail.com"}'
```

Follow the OAuth flow in browser. Token saved to `~/.google_workspace_mcp/credentials/<email>.json`.

### Step 6: Set up Custom Search (OPTIONAL — API closed to new customers since 2025)

**WARNING**: Google closed the Custom Search JSON API to new customers in 2025 (sunset Jan 2027). New projects get 403 errors even with valid API key + enabled API. Use agent-browser direct Google Maps search instead (see "Google Maps Business Research Workflow" above).

If your project already has Custom Search JSON API access, this step sets it up. Requires agent-browser.

```bash
# 1. Launch Chrome with CDP
start-chrome-debug

# 2. Use agent-browser to navigate to Google Cloud Console
agent-browser open "https://console.cloud.google.com/apis/credentials" && agent-browser wait --load networkidle && agent-browser snapshot -i --compact

# 3. Click "Create Credentials" > "API Key"
# 4. Copy the generated API key

# 5. Navigate to Programmable Search Engine
agent-browser open "https://programmablesearchengine.google.com/controlpanel/create" && agent-browser wait --load networkidle && agent-browser snapshot -i --compact

# 6. Create a search engine that searches the whole web
# 7. Copy the Search Engine ID (cx value)

# 8. Add both to env file
echo 'GOOGLE_PSE_API_KEY=your-api-key-here' >> ~/.config/google-workspace-cli/env
echo 'GOOGLE_PSE_ENGINE_ID=your-engine-id-here' >> ~/.config/google-workspace-cli/env

# 9. Verify it works
gw --cli search_custom --args '{"user_google_email": "your@gmail.com", "q": "test query"}'
```

---

## Common Workflows

### Check and respond to email
```bash
gw --cli search_gmail_messages --args '{"user_google_email": "calebdanemusic@gmail.com", "query": "is:unread", "page_size": 5}'
gw --cli get_gmail_message_content --args '{"user_google_email": "calebdanemusic@gmail.com", "message_id": "MSG_ID"}'
gw --cli send_gmail_message --args '{"user_google_email": "calebdanemusic@gmail.com", "to": "reply@email.com", "subject": "Re: Subject", "body": "Reply text", "thread_id": "THREAD_ID"}'
```

### Create and populate a spreadsheet
```bash
gw --cli create_spreadsheet --args '{"user_google_email": "calebdanemusic@gmail.com", "title": "My Data"}'
# Use the returned spreadsheet_id:
gw --cli modify_sheet_values --args '{"user_google_email": "calebdanemusic@gmail.com", "spreadsheet_id": "RETURNED_ID", "range_name": "Sheet1!A1", "values": [["Col A", "Col B"], ["row1a", "row1b"], ["row2a", "row2b"]]}'
```

### Read a Google Doc and export to PDF
```bash
gw --cli get_doc_as_markdown --args '{"user_google_email": "calebdanemusic@gmail.com", "document_id": "DOC_ID"}'
gw --cli export_doc_to_pdf --args '{"user_google_email": "calebdanemusic@gmail.com", "document_id": "DOC_ID"}'
```

### Manage calendar events
```bash
gw --cli get_events --args '{"user_google_email": "calebdanemusic@gmail.com", "calendar_id": "primary", "time_min": "2026-03-11T00:00:00Z", "time_max": "2026-03-18T00:00:00Z"}'
gw --cli manage_event --args '{"user_google_email": "calebdanemusic@gmail.com", "action": "create", "calendar_id": "primary", "summary": "New Event", "start_time": "2026-03-12T14:00:00+08:00", "end_time": "2026-03-12T15:00:00+08:00"}'
```
