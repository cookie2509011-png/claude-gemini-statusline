# Claude & Antigravity CLI Statusline

A lightweight, real-time monitoring tool for developer AI CLI tools. It provides color-coded context window utilization and rate-limit pacing indicators for both **Claude Code** (`claude`) and **Antigravity CLI** (`gemini`).

![Statusline Preview](statusline_preview.png)

---

## Features

- **Dual Support:** Natively supports Claude Code's custom `statusline-command` hook and falls back to tracking Gemini's Antigravity CLI usage.
- **Pacing Intelligence (`p:XX%`):** Calculates how much of the rate-limit window has elapsed vs. how much you've consumed (for Claude), alerting you (via Green/Yellow/Red colors) if you are pacing to hit limits too early.
- **Color-Coded Statuses:** Immediate visual cues based on usage and rate thresholds.
- **Effort Badge:** Shows the active reasoning effort level (`[medium]`), colour-coded from blue (low) through green, yellow and orange to red (max).
- **Session Cost & Duration:** Dimmed trailing segment with the running session cost (`$3.43`), elapsed time (`1h15m`) and the time of last activity (`@9:20`).
- **Usage Logging:** Appends each sample to `usage_history.jsonl` in your Claude config directory for later charting.
- **Cross-Platform:** Runs on macOS, Linux and Windows. The Python implementation is dependency-free and handles Windows path separators and console colour modes; the shell implementation supports both BSD and GNU coreutils.
- **Dual Implementations:** Available as both a lightweight Shell script (`statusline.sh`) and a full-featured Python script (`statusline.py`).

---

## How It Works

1. **Claude Code:** Claude Code pipes its active session metadata (JSON) via standard input (`stdin`) to the script.
2. **Antigravity / Gemini CLI:** When no stdin JSON is present (or when using Gemini), the Python script falls back to parsing the local `~/.gemini/antigravity-cli/history.jsonl` database to calculate real-time usage metrics against Gemini's daily rate limit.

---

## Google AI / Gemini CLI Rate Limits

According to the official Google for Developers documentation, the daily request quotas for the Gemini CLI and developer agent interfaces are structured as follows:

| Tier | Requests Per Minute (RPM) | Daily Max Requests (RPD) |
| :--- | :---: | :---: |
| Free Tier (Personal) | 60 | 1,000 |
| **Google AI Pro** (Default) | 120 | **1,500** |
| Google AI Ultra | 120 | 2,000 |
| Standard | 120 | 1,500 |
| Enterprise | 120 | 2,000 |

*Sources: [Google Cloud Gemini Quotas & Limits](https://docs.cloud.google.com/gemini/docs/quotas)*

*   **Google AI Pro Default:** This script currently defaults to the **Google AI Pro** tier limit of **1,500 requests per day**.
*   **Dynamic Tier Scaling:** The script is prepared to leverage the `"plan_tier"` field passed by the CLI payload to dynamically scale these daily limits automatically in future releases.

---

## Installation & Setup

### 1. Clone the repository
Clone this project into your preferred directory:
```bash
git clone https://github.com/cookie2509011-png/claude-antigravity-statusline.git
cd claude-antigravity-statusline
chmod +x statusline.py statusline.sh
```

### 2. Configure Claude Code / Gemini CLI
To display the status line, configure it via your global CLI configuration file (e.g. `~/.claude/settings.json` or `~/.gemini/antigravity-cli/settings.json`):

```json
{
  "statusLine": {
    "type": "command",
    "command": "python3 /absolute/path/to/claude-antigravity-statusline/statusline.py"
  }
}
```

### Windows

Use the Python implementation - `statusline.sh` depends on `jq` and POSIX
`date`/`stat`, which native Windows shells do not provide.

In `%USERPROFILE%\.claude\settings.json`, note that **backslashes must be
escaped** in JSON (`\\`), or use forward slashes, which Windows accepts too:

```json
{
  "statusLine": {
    "type": "command",
    "command": "python C:\\Users\\you\\claude-antigravity-statusline\\statusline.py"
  }
}
```

```json
{
  "statusLine": {
    "type": "command",
    "command": "python C:/Users/you/claude-antigravity-statusline/statusline.py"
  }
}
```

Notes:
- Use `python` (not `python3`) - the `python3` shim is often absent on Windows.
- The script enables ANSI colours on legacy `conhost.exe`; Windows Terminal
  works out of the box.
- Under Git Bash / MSYS2 / WSL, `statusline.sh` works as well; it detects GNU
  coreutils and converts Windows paths via `cygpath`.
- `CLAUDE_CONFIG_DIR` is honoured if you keep your Claude config elsewhere.

### 3. Integration with tmux (Optional)
If you want to view your token pacing in your `tmux` status bar, add the command to your `~/.tmux.conf`:

```tmux
set -g status-right "#(python3 /absolute/path/to/claude-antigravity-statusline/statusline.py)"
```

---

## Visual Format Explained

### Common Fields:
- **`59k/1049k (6%)`** – Tokens used in the current context window / Total context window capacity.

### Claude-specific:
- **`5h:12% (p:8%, ~03:40)`** – 5-hour rolling request usage. `p:8%` indicates that 8% of the time window has passed. `~03:40` is the estimated time when the window resets.
- **`7d:2% (p:1%)`** – 7-day rolling request usage compared to elapsed time window pace.

- **`[medium]`** - Active reasoning effort level. Blue `low`, green `medium`, yellow `high`, orange `xhigh`, red `max`.
- **`$3.43 · 1h15m (@9:20)`** - Session cost in USD, elapsed session time, and the time of the last transcript write.

### Gemini-specific:
- **`24h:82/1500 (5.5%)`** – 24-hour rolling request usage. Shows the raw count of requests made in the last 24 hours (`82`), the daily limit (`1500`), and the percentage (`5.5%`).

**Colors:**
- <span style="color:green">**Green**</span>: Usage is below or on pace with the elapsed time (or below 50% for Gemini).
- <span style="color:yellow">**Yellow**</span>: Usage is slightly exceeding elapsed time pace (or between 50% and 80% for Gemini).
- <span style="color:red">**Red**</span>: Usage is significantly exceeding pacing (or context window is >80% full, or rate limit is >80% consumed).

---

## License

This project is licensed under the MIT License.
