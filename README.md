# Claude & Gemini CLI Statusline

A lightweight, real-time monitoring tool for developer AI CLI tools. It provides color-coded context window utilization and rate-limit pacing indicators for both **Claude Code** (`claude`) and **Antigravity CLI** (`gemini`).

It displays session metrics directly in your status line or terminal prompt:
```text
Claude 3.5 Sonnet | 10k/200k (5%) | 5h:12% (p:8%, ~03:40) 7d:2% (p:1%)
```

---

## Features

- **Dual Support:** Natively supports Claude Code's custom `statusline-command` hook and falls back to tracking Gemini's Antigravity CLI usage.
- **Pacing Intelligence (`p:XX%`):** Calculates how much of the rate-limit window has elapsed vs. how much you've consumed, alerting you (via Green/Yellow/Red colors) if you are pacing to hit limits too early.
- **Color-Coded Statuses:** Immediate visual cues based on usage and rate thresholds.
- **Dual Implementations:** Available as both a lightweight Shell script (`statusline.sh`) and a full-featured Python script (`statusline.py`).

---

## How It Works

1. **Claude Code:** Claude Code pipes its active session metadata (JSON) via standard input (`stdin`) to the script.
2. **Antigravity / Gemini CLI:** When no stdin JSON is present (or when using Gemini), the Python script falls back to parsing the local `~/.gemini/antigravity-cli/history.jsonl` database to calculate real-time usage metrics against Gemini's 5-hour and 7-day rate limits.

---

## Installation & Setup

### 1. Clone the repository
Clone this project into your preferred directory (e.g., `~/.claude/` or `~/bin/`):
```bash
git clone https://github.com/cookie2509011-png/claude-gemini-statusline.git
cd claude-gemini-statusline
chmod +x statusline.py statusline.sh
```

### 2. Configure Claude Code
To display the status line in Claude Code, configure it via your global Claude configuration file (`~/.claude/settings.json`):

```json
{
  "statusLine": {
    "type": "command",
    "command": "/absolute/path/to/claude-gemini-statusline/statusline.sh"
  }
}
```
*Note: You can replace `statusline.sh` with `python3 /absolute/path/to/claude-gemini-statusline/statusline.py` to use the Python implementation.*

### 3. Integration with tmux (Optional)
If you want to view your token pacing in your `tmux` status bar, add the command to your `~/.tmux.conf`:

```tmux
set -g status-right "#(python3 /absolute/path/to/claude-gemini-statusline/statusline.py)"
```

---

## Visual Format Explained

- **`10k/200k (5%)`** – Tokens used in the current context window / Total context window capacity.
- **`5h:12% (p:8%, ~03:40)`** – 5-hour rolling request usage. `p:8%` indicates that 8% of the time window has passed. `~03:40` is the estimated time when the window resets.
- **`7d:2% (p:1%)`** – 7-day rolling request usage compared to elapsed time window pace.

**Colors:**
- <span style="color:green">**Green**</span>: Usage is below or on pace with the elapsed time.
- <span style="color:yellow">**Yellow**</span>: Usage is slightly exceeding elapsed time pace.
- <span style="color:red">**Red**</span>: Usage is significantly exceeding pacing (or context window is >80% full).

---

## License

This project is licensed under the MIT License.
