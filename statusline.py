#!/usr/bin/env python3
"""
Claude & Antigravity CLI statusline.

Cross-platform (macOS / Linux / Windows). All filesystem paths are built with
pathlib so that Windows backslash separators and drive letters are handled
correctly, and ANSI colour output is enabled explicitly on Windows consoles.

Reads the CLI session JSON from stdin and prints a single status line.
"""
import sys
import json
import time
import math
import os
import datetime
from pathlib import Path

# --------------------------------------------------------------------------
# Platform setup
# --------------------------------------------------------------------------

IS_WINDOWS = os.name == "nt"


def enable_ansi_colors():
    """Enable ANSI escape sequence processing on legacy Windows consoles.

    Windows Terminal and PowerShell 7 handle this already, but conhost.exe
    (cmd.exe, older PowerShell) needs ENABLE_VIRTUAL_TERMINAL_PROCESSING set
    or the escape codes are printed literally.
    """
    if not IS_WINDOWS:
        return
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004
        for handle_id in (-11, -12):  # STD_OUTPUT_HANDLE, STD_ERROR_HANDLE
            handle = kernel32.GetStdHandle(handle_id)
            mode = ctypes.c_ulong()
            if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                kernel32.SetConsoleMode(
                    handle, mode.value | ENABLE_VIRTUAL_TERMINAL_PROCESSING
                )
    except Exception:
        pass


def configure_stdio():
    """Force UTF-8 on stdin/stdout.

    On Windows the default console code page is often cp949/cp1252, which
    raises UnicodeDecodeError on non-ASCII session data (e.g. Korean paths).
    """
    for stream in (sys.stdin, sys.stdout):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def claude_config_dir():
    """Resolve the Claude config directory in a platform-agnostic way."""
    env = os.environ.get("CLAUDE_CONFIG_DIR")
    if env:
        return Path(env).expanduser()
    return Path.home() / ".claude"


def antigravity_history_path():
    """Resolve the Antigravity CLI history file."""
    env = os.environ.get("ANTIGRAVITY_HISTORY_PATH")
    if env:
        return Path(env).expanduser()
    return Path.home() / ".gemini" / "antigravity-cli" / "history.jsonl"


# --------------------------------------------------------------------------
# Colours
# --------------------------------------------------------------------------

RESET = "\033[0m"
RED = "\033[31m"
ORANGE = "\033[38;5;208m"
YELLOW = "\033[33m"
GREEN = "\033[32m"
BLUE = "\033[34m"
GRAY = "\033[90m"

EFFORT_COLORS = {
    "max": RED,
    "xhigh": ORANGE,
    "high": YELLOW,
    "medium": GREEN,
    "low": BLUE,
}


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def compute_pace(resets_at, window_sec, now):
    """Percentage of the rate-limit window that has already elapsed."""
    if not resets_at:
        return None
    start = resets_at - window_sec
    elapsed = max(0, min(now - start, window_sec))
    return round((elapsed / window_sec) * 100)


def build_rate_seg(label, actual, pace, reset_time=None):
    """Colour a rate-limit segment by usage-versus-pace overshoot."""
    if actual is None:
        return ""
    actual_int = round(actual)
    if pace is not None:
        pace_int = round(pace)
        over = actual_int - pace_int
        color = RED if over >= 20 else YELLOW if over > 0 else GREEN
        if reset_time:
            seg = f"{label}:{actual_int}% (p:{pace_int}%, ~{reset_time})"
        else:
            seg = f"{label}:{actual_int}% (p:{pace_int}%)"
    else:
        color = RED if actual_int >= 80 else YELLOW if actual_int >= 50 else GREEN
        if reset_time:
            seg = f"{label}:{actual_int}% (~{reset_time})"
        else:
            seg = f"{label}:{actual_int}%"
    return f"{color}{seg}{RESET}"


def format_local_time(epoch):
    """Format an epoch as local wall-clock HH:MM.

    Uses the machine's local timezone rather than a hardcoded offset, so the
    reset time is correct regardless of where the user is.
    """
    try:
        return datetime.datetime.fromtimestamp(epoch).strftime("%H:%M")
    except Exception:
        return None


def format_duration(ms):
    """Human-readable session duration: 45s / 12m / 3h07m."""
    try:
        s = int(ms) // 1000
    except (TypeError, ValueError):
        return None
    if s < 60:
        return f"{s}s"
    if s < 3600:
        return f"{s // 60}m"
    return f"{s // 3600}h{(s % 3600) // 60:02d}m"


def count_history_entries(path, start, end):
    """Count Antigravity history entries whose timestamp falls in [start, end]."""
    count = 0
    try:
        with path.open("r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    ts = int(json.loads(line).get("timestamp", 0) / 1000)
                except Exception:
                    continue
                if start <= ts <= end:
                    count += 1
    except Exception:
        pass
    return count


def log_usage(entry):
    """Append a usage sample to usage_history.jsonl for later charting."""
    try:
        log_dir = claude_config_dir()
        log_dir.mkdir(parents=True, exist_ok=True)
        with (log_dir / "usage_history.jsonl").open("a", encoding="utf-8") as lf:
            lf.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except Exception:
        pass


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------

def main():
    enable_ansi_colors()
    configure_stdio()

    try:
        data = json.load(sys.stdin)
    except Exception:
        # No JSON on stdin - nothing to render.
        return

    product = data.get("product", "claude")
    now = int(time.time())

    ctx = data.get("context_window") or {}
    used = ctx.get("used_percentage")
    total_input = ctx.get("total_input_tokens")
    window_size = ctx.get("context_window_size")

    # Model display name (may be a string or an object depending on CLI).
    model_raw = data.get("model")
    if model_raw is None:
        model = "Antigravity"
    elif isinstance(model_raw, dict):
        model = model_raw.get("display_name") or model_raw.get("name") or "Antigravity"
    else:
        model = str(model_raw)

    effort = (data.get("effort") or {}).get("level")

    rl = data.get("rate_limits") or {}
    five = rl.get("five_hour") or {}
    seven = rl.get("seven_day") or {}

    # Fallback: derive rate limits from local history for Gemini / Antigravity.
    if not five or not seven:
        history = antigravity_history_path()
        if history.exists():
            sec5h = 5 * 3600
            reset5h = int(math.ceil(now / sec5h) * sec5h)
            sec7d = 7 * 24 * 3600
            reset7d = int(math.ceil(now / sec7d) * sec7d)

            count5h = count_history_entries(history, reset5h - sec5h, now)
            count7d = count_history_entries(history, reset7d - sec7d, now)

            five = {"used_percentage": round((count5h / 50) * 100), "resets_at": reset5h}
            seven = {"used_percentage": round((count7d / 500) * 100), "resets_at": reset7d}

    # --- Context window segment (with effort badge) ---
    if used is None:
        ctx_color = ""
        used_int = None
    else:
        used_int = round(used)
        ctx_color = RED if used_int >= 80 else YELLOW if used_int >= 50 else GREEN

    if effort:
        badge = f" {EFFORT_COLORS.get(effort, '')}[{effort}]{RESET}{ctx_color}"
    else:
        badge = ""

    if used_int is None:
        ctx_str = f"{model}{badge} | Context: --"
    elif total_input and window_size:
        ctx_str = (
            f"{model}{badge} | {round(total_input / 1000)}k"
            f"/{round(window_size / 1000)}k ({used_int}%)"
        )
    else:
        ctx_str = f"{model}{badge} | Context: {used_int}%"

    # --- Antigravity: 24h request counter, then done ---
    if product == "antigravity":
        history = antigravity_history_path()
        count24h = (
            count_history_entries(history, now - 24 * 3600, now)
            if history.exists()
            else 0
        )
        used_pct = (count24h / 1500) * 100
        color = RED if used_pct >= 80 else YELLOW if used_pct >= 50 else GREEN
        rate_str = f"{color}24h:{count24h}/1500 ({used_pct:.1f}%){RESET}"
        sys.stdout.write(f"{ctx_color}{ctx_str}{RESET} | {rate_str}")
        return

    # --- Claude: rate-limit segments ---
    rate_parts = []
    if five.get("used_percentage") is not None:
        reset_time = format_local_time(five["resets_at"]) if five.get("resets_at") else None
        seg = build_rate_seg(
            "5h",
            five["used_percentage"],
            compute_pace(five.get("resets_at"), 18000, now),
            reset_time,
        )
        if seg:
            rate_parts.append(seg)
    if seven.get("used_percentage") is not None:
        seg = build_rate_seg(
            "7d",
            seven["used_percentage"],
            compute_pace(seven.get("resets_at"), 604800, now),
        )
        if seg:
            rate_parts.append(seg)

    # --- Session cost + duration segment ---
    cost = data.get("cost") or {}
    cost_parts = []
    cost_usd = cost.get("total_cost_usd")
    if cost_usd is not None:
        try:
            cost_parts.append(f"${float(cost_usd):.2f}")
        except (TypeError, ValueError):
            pass

    dur_fmt = format_duration(cost.get("total_duration_ms"))
    if dur_fmt:
        transcript = data.get("transcript_path")
        if transcript:
            try:
                # Path() normalises separators, so Windows paths from the CLI
                # payload resolve regardless of slash direction.
                tpath = Path(transcript).expanduser()
                if tpath.is_file():
                    last = (
                        datetime.datetime.fromtimestamp(tpath.stat().st_mtime)
                        .strftime("%H:%M")
                        .lstrip("0")
                    )
                    dur_fmt = f"{dur_fmt} (@{last})"
            except Exception:
                pass
        cost_parts.append(dur_fmt)

    # --- Log for web charts ---
    log_usage(
        {
            "timestamp": now,
            "model": model,
            "five_hour_used": five.get("used_percentage"),
            "five_hour_resets_at": five.get("resets_at"),
            "seven_day_used": seven.get("used_percentage"),
            "seven_day_resets_at": seven.get("resets_at"),
            "context_used": used,
            "total_input": total_input,
            "window_size": window_size,
        }
    )

    # --- Combine and print ---
    out = f"{ctx_color}{ctx_str}{RESET}"
    if rate_parts:
        out += " | " + " ".join(rate_parts)
    if cost_parts:
        out += f" | {GRAY}{' · '.join(cost_parts)}{RESET}"
    sys.stdout.write(out)


if __name__ == "__main__":
    main()
