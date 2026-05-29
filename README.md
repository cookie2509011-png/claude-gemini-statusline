# Claude & Antigravity CLI Statusline

A lightweight, real-time monitoring tool for developer AI CLI tools. It provides color-coded context window utilization and rate-limit pacing indicators for both **Claude Code** (`claude`) and **Antigravity CLI** (`gemini`).

### Format Previews

* **Claude Code:**
  ```text
  Claude 3.5 Sonnet | 10k/200k (5%) | 5h:12% (p:8%, ~03:40) 7d:2% (p:1%)
  ```
* **Antigravity / Gemini CLI:**
  ```text
  Gemini 3.1 Pro (Low) | 59k/1049k (6%) | 24h:82/1500 (5.5%)
  ```

---

## Features

- **Dual Support:** Natively supports Claude Code's custom `statusline-command` hook and falls back to tracking Gemini's Antigravity CLI usage.
- **Pacing Intelligence (`p:XX%`):** Calculates how much of the rate-limit window has elapsed vs. how much you've consumed (for Claude), alerting you (via Green/Yellow/Red colors) if you are pacing to hit limits too early.
- **Color-Coded Statuses:** Immediate visual cues based on usage and rate thresholds.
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

### Gemini-specific:
- **`24h:82/1500 (5.5%)`** – 24-hour rolling request usage. Shows the raw count of requests made in the last 24 hours (`82`), the daily limit (`1500`), and the percentage (`5.5%`).

**Colors:**
- <span style="color:green">**Green**</span>: Usage is below or on pace with the elapsed time (or below 50% for Gemini).
- <span style="color:yellow">**Yellow**</span>: Usage is slightly exceeding elapsed time pace (or between 50% and 80% for Gemini).
- <span style="color:red">**Red**</span>: Usage is significantly exceeding pacing (or context window is >80% full, or rate limit is >80% consumed).

---

## License

This project is licensed under the MIT License.
