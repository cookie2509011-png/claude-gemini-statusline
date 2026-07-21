#!/bin/sh
# Claude Code statusline (POSIX shell implementation).
#
# Works on macOS (BSD coreutils), Linux (GNU coreutils) and Git Bash / MSYS2 /
# WSL on Windows. For native Windows shells (cmd.exe, PowerShell) use
# statusline.py instead - it has no external dependencies beyond Python 3.
#
# Requires: jq, awk
input=$(cat)

used=$(echo "$input" | jq -r '.context_window.used_percentage // empty')
total_input=$(echo "$input" | jq -r '.context_window.total_input_tokens // empty')
window_size=$(echo "$input" | jq -r '.context_window.context_window_size // empty')
model=$(echo "$input" | jq -r '.model.display_name // empty')

five_hour=$(echo "$input" | jq -r '.rate_limits.five_hour.used_percentage // empty')
five_resets=$(echo "$input" | jq -r '.rate_limits.five_hour.resets_at // empty')
seven_day=$(echo "$input" | jq -r '.rate_limits.seven_day.used_percentage // empty')
seven_resets=$(echo "$input" | jq -r '.rate_limits.seven_day.resets_at // empty')

cost_usd=$(echo "$input" | jq -r '.cost.total_cost_usd // empty')
dur_ms=$(echo "$input" | jq -r '.cost.total_duration_ms // empty')
transcript=$(echo "$input" | jq -r '.transcript_path // empty')

now=$(date +%s)
reset="\033[0m"

# Claude config dir, overridable; defaults to $HOME/.claude on every platform.
config_dir="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"

# --- Portable date/stat wrappers (BSD vs GNU coreutils) ---

# epoch_to_hm <epoch> -> local HH:MM
epoch_to_hm() {
  date -r "$1" "+%H:%M" 2>/dev/null || date -d "@$1" "+%H:%M" 2>/dev/null
}

# file_mtime <path> -> epoch
file_mtime() {
  stat -f %m "$1" 2>/dev/null || stat -c %Y "$1" 2>/dev/null
}

# to_unix_path <path> -> normalise a Windows path for Git Bash / MSYS shells
to_unix_path() {
  if command -v cygpath >/dev/null 2>&1; then
    cygpath -u "$1" 2>/dev/null || echo "$1"
  else
    echo "$1"
  fi
}

# --- Effort level color (max=red xhigh=orange high=yellow medium=green low=blue) ---
effort=$(echo "$input" | jq -r '.effort.level // empty')
case "$effort" in
  max)    ec="\033[31m" ;;        # red
  xhigh)  ec="\033[38;5;208m" ;;  # orange
  high)   ec="\033[33m" ;;        # yellow
  medium) ec="\033[32m" ;;        # green
  low)    ec="\033[34m" ;;        # blue
  *)      ec="" ;;
esac

# --- Context window segment ---
if [ -z "$used" ]; then
  ctx_color=""
  effort_seg="${effort:+ ${ec}[${effort}]${reset}${ctx_color}}"
  ctx_str="${model}${effort_seg} | Context: --"
else
  used_int=$(printf "%.0f" "$used")
  if [ "$used_int" -ge 80 ]; then
    ctx_color="\033[31m"
  elif [ "$used_int" -ge 50 ]; then
    ctx_color="\033[33m"
  else
    ctx_color="\033[32m"
  fi
  effort_seg="${effort:+ ${ec}[${effort}]${reset}${ctx_color}}"
  if [ -n "$total_input" ] && [ -n "$window_size" ]; then
    used_k=$(echo "$total_input" | awk '{printf "%.0fk", $1/1000}')
    total_k=$(echo "$window_size" | awk '{printf "%.0fk", $1/1000}')
    ctx_str="${model}${effort_seg} | ${used_k}/${total_k} (${used_int}%)"
  else
    ctx_str="${model}${effort_seg} | Context: ${used_int}%"
  fi
fi

# --- Compute pace for a rate limit window ---
# usage: compute_pace <resets_at> <window_seconds>
# prints pace percentage (0-100)
compute_pace() {
  resets_at="$1"
  window_sec="$2"
  if [ -z "$resets_at" ]; then echo ""; return; fi
  echo "$resets_at $window_sec $now" | awk '{
    start = $1 - $2
    elapsed = $3 - start
    if (elapsed < 0) elapsed = 0
    if (elapsed > $2) elapsed = $2
    printf "%.0f", (elapsed / $2) * 100
  }'
}

# --- Rate limit segment builder ---
# usage: build_rate_seg <label> <actual_pct> <pace_pct> [reset_time]
# prints colored segment string
build_rate_seg() {
  label="$1"
  actual="$2"
  pace="$3"
  reset_time="$4"

  if [ -z "$actual" ]; then echo ""; return; fi
  actual_int=$(printf "%.0f" "$actual")

  if [ -n "$pace" ]; then
    pace_int=$(printf "%.0f" "$pace")
    over=$((actual_int - pace_int))
    if [ "$over" -ge 20 ]; then
      color="\033[31m"
    elif [ "$over" -gt 0 ]; then
      color="\033[33m"
    else
      color="\033[32m"
    fi
    if [ -n "$reset_time" ]; then
      seg="${label}:${actual_int}% (p:${pace_int}%, ~${reset_time})"
    else
      seg="${label}:${actual_int}% (p:${pace_int}%)"
    fi
  else
    # fallback: no pace info, color by absolute %
    if [ "$actual_int" -ge 80 ]; then
      color="\033[31m"
    elif [ "$actual_int" -ge 50 ]; then
      color="\033[33m"
    else
      color="\033[32m"
    fi
    if [ -n "$reset_time" ]; then
      seg="${label}:${actual_int}% (~${reset_time})"
    else
      seg="${label}:${actual_int}%"
    fi
  fi

  printf "%b%s%b" "$color" "$seg" "$reset"
}

# --- Build rate string ---
rate_str=""

if [ -n "$five_hour" ]; then
  five_pace=$(compute_pace "$five_resets" 18000)
  five_reset_time=""
  if [ -n "$five_resets" ]; then
    five_reset_time=$(epoch_to_hm "$five_resets")
  fi
  seg=$(build_rate_seg "5h" "$five_hour" "$five_pace" "$five_reset_time")
  rate_str="${seg}"
fi

if [ -n "$seven_day" ]; then
  seven_pace=$(compute_pace "$seven_resets" 604800)
  seg=$(build_rate_seg "7d" "$seven_day" "$seven_pace")
  if [ -n "$rate_str" ]; then
    rate_str="${rate_str} ${seg}"
  else
    rate_str="${seg}"
  fi
fi

# --- Session cost + duration segment (dim gray) ---
cost_str=""
cost_parts=""
if [ -n "$cost_usd" ]; then
  cost_parts=$(printf '$%.2f' "$cost_usd")
fi
if [ -n "$dur_ms" ]; then
  dur_fmt=$(echo "$dur_ms" | awk '{
    s = int($1/1000)
    if (s < 60)        { printf "%ds", s }
    else if (s < 3600) { printf "%dm", int(s/60) }
    else               { printf "%dh%02dm", int(s/3600), int((s%3600)/60) }
  }')
  if [ -n "$transcript" ]; then
    transcript=$(to_unix_path "$transcript")
    if [ -f "$transcript" ]; then
      mtime=$(file_mtime "$transcript")
      if [ -n "$mtime" ]; then
        last=$(epoch_to_hm "$mtime"); last=${last#0}
        dur_fmt="${dur_fmt} (@${last})"
      fi
    fi
  fi
  if [ -n "$cost_parts" ]; then
    cost_parts="${cost_parts} · ${dur_fmt}"
  else
    cost_parts="${dur_fmt}"
  fi
fi
if [ -n "$cost_parts" ]; then
  cost_str="\033[90m${cost_parts}${reset}"
fi

# --- Combine and print ---
printf "%b%b%b" "$ctx_color" "$ctx_str" "$reset"
if [ -n "$rate_str" ]; then
  printf " | %s" "$rate_str"
fi
if [ -n "$cost_str" ]; then
  printf " | %b" "$cost_str"
fi

# --- Log limits to usage_history.jsonl for web charts ---
if [ -d "$config_dir" ]; then
  echo "$input" | jq -c --arg ts "$now" '
    {
      timestamp: ($ts | tonumber),
      model: (.model.display_name // .model // "Claude"),
      five_hour_used: (.rate_limits.five_hour.used_percentage // null),
      five_hour_resets_at: (.rate_limits.five_hour.resets_at // null),
      seven_day_used: (.rate_limits.seven_day.used_percentage // null),
      seven_day_resets_at: (.rate_limits.seven_day.resets_at // null),
      context_used: (.context_window.used_percentage // null),
      total_input: (.context_window.total_input_tokens // null),
      window_size: (.context_window.context_window_size // null)
    }
  ' >> "$config_dir/usage_history.jsonl" 2>/dev/null || true
fi
