#!/usr/bin/env python3
import sys
import json
import time
import math
import os

def compute_pace(resets_at, window_sec, now):
    if not resets_at:
        return None
    start = resets_at - window_sec
    elapsed = now - start
    elapsed = max(0, min(elapsed, window_sec))
    return round((elapsed / window_sec) * 100)

def build_rate_seg(label, actual, pace, reset_time=None):
    if actual is None:
        return ""
    actual_int = round(actual)
    reset = "\033[0m"
    if pace is not None:
        pace_int = round(pace)
        over = actual_int - pace_int
        color = "\033[31m" if over >= 20 else "\033[33m" if over > 0 else "\033[32m"
        if reset_time:
            seg = f"{label}:{actual_int}% (p:{pace_int}%, ~{reset_time})"
        else:
            seg = f"{label}:{actual_int}% (p:{pace_int}%)"
    else:
        color = "\033[31m" if actual_int >= 80 else "\033[33m" if actual_int >= 50 else "\033[32m"
        if reset_time:
            seg = f"{label}:{actual_int}% (~{reset_time})"
        else:
            seg = f"{label}:{actual_int}%"
    return f"{color}{seg}{reset}"

def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        # If no json on stdin, exit gracefully
        return

    product = data.get("product", "claude")
    now = int(time.time())
    reset = "\033[0m"

    ctx = data.get("context_window", {})
    used = ctx.get("used_percentage")
    total_input = ctx.get("total_input_tokens")
    window_size = ctx.get("context_window_size")
    
    # Standardize model display name
    model_raw = data.get("model")
    if model_raw is None:
        model = "Antigravity"
    elif isinstance(model_raw, dict):
        model = model_raw.get("display_name", "") or model_raw.get("name", "Antigravity")
    else:
        model = str(model_raw)

    rl = data.get("rate_limits", {})
    five = rl.get("five_hour", {})
    seven = rl.get("seven_day", {})

    # Fallback to local history parsing for Gemini / Antigravity CLI
    if not five or not seven:
        try:
            history_path = os.path.expanduser('~/.gemini/antigravity-cli/history.jsonl')
            if os.path.exists(history_path):
                sec5h = 5 * 3600
                reset5h = int(math.ceil(now / sec5h) * sec5h)
                start5h = reset5h - sec5h
                limit5h = 50

                sec7d = 7 * 24 * 3600
                reset7d = int(math.ceil(now / sec7d) * sec7d)
                start7d = reset7d - sec7d
                limit7d = 500

                count5h = 0
                count7d = 0

                with open(history_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            entry = json.loads(line)
                            ts = int(entry.get("timestamp", 0) / 1000)
                            if start5h <= ts <= now:
                                count5h += 1
                            if start7d <= ts <= now:
                                count7d += 1
                        except Exception:
                            pass

                pace5h = round(((now - start5h) / sec5h) * 100)
                pace7d = round(((now - start7d) / sec7d) * 100)

                actualPct5h = round((count5h / limit5h) * 100)
                actualPct7d = round((count7d / limit7d) * 100)

                five = {"used_percentage": actualPct5h, "resets_at": reset5h}
                seven = {"used_percentage": actualPct7d, "resets_at": reset7d}
        except Exception:
            pass

    if used is None:
        ctx_color, ctx_str = "", f"{model} | Context: --"
    else:
        used_int = round(used)
        ctx_color = "\033[31m" if used_int >= 80 else "\033[33m" if used_int >= 50 else "\033[32m"
        if total_input and window_size:
            used_k = f"{round(total_input / 1000)}k"
            total_k = f"{round(window_size / 1000)}k"
            ctx_str = f"{model} | {used_k}/{total_k} ({used_int}%)"
        else:
            ctx_str = f"{model} | Context: {used_int}%"

    if product == "antigravity":
        count24h = 0
        try:
            history_path = os.path.expanduser('~/.gemini/antigravity-cli/history.jsonl')
            if os.path.exists(history_path):
                sec24h = 24 * 3600
                start24h = now - sec24h
                with open(history_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            entry = json.loads(line)
                            ts = int(entry.get("timestamp", 0) / 1000)
                            if start24h <= ts <= now:
                                count24h += 1
                        except Exception:
                            pass
        except Exception:
            pass

        used_pct = (count24h / 1500) * 100
        rate_color = "\033[31m" if used_pct >= 80 else "\033[33m" if used_pct >= 50 else "\033[32m"
        rate_str = f"{rate_color}24h:{used_pct:.1f}% ({count24h}/1500){reset}"
        print(f"{ctx_color}{ctx_str}{reset} | {rate_str}", end="")
        return

    rate_parts = []
    if five and five.get("used_percentage") is not None:
        reset_time = None
        if five.get("resets_at"):
            try:
                import datetime
                dt = datetime.datetime.fromtimestamp(five["resets_at"], tz=datetime.timezone(datetime.timedelta(hours=9)))
                reset_time = dt.strftime("%H:%M")
            except Exception:
                pass
        seg = build_rate_seg("5h", five["used_percentage"], compute_pace(five.get("resets_at"), 18000, now), reset_time)
        if seg:
            rate_parts.append(seg)
    if seven and seven.get("used_percentage") is not None:
        seg = build_rate_seg("7d", seven["used_percentage"], compute_pace(seven.get("resets_at"), 604800, now))
        if seg:
            rate_parts.append(seg)

    if rate_parts:
        print(f"{ctx_color}{ctx_str}{reset} | {' '.join(rate_parts)}", end="")
    else:
        print(f"{ctx_color}{ctx_str}{reset}", end="")

if __name__ == "__main__":
    main()
