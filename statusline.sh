#!/bin/sh
input=$(cat)

used=$(echo "$input" | jq -r '.context_window.used_percentage // empty')
total_input=$(echo "$input" | jq -r '.context_window.total_input_tokens // empty')
window_size=$(echo "$input" | jq -r '.context_window.context_window_size // empty')
model=$(echo "$input" | jq -r '.model.display_name // empty')

five_hour=$(echo "$input" | jq -r '.rate_limits.five_hour.used_percentage // empty')
five_resets=$(echo "$input" | jq -r '.rate_limits.five_hour.resets_at // empty')
seven_day=$(echo "$input" | jq -r '.rate_limits.seven_day.used_percentage // empty')
seven_resets=$(echo "$input" | jq -r '.rate_limits.seven_day.resets_at // empty')

now=$(date +%s)
reset="\033[0m"

# --- Context window segment ---
if [ -z "$used" ]; then
  ctx_str="${model} | Context: --"
  ctx_color=""
else
  used_int=$(printf "%.0f" "$used")
  if [ "$used_int" -ge 80 ]; then
    ctx_color="\033[31m"
  elif [ "$used_int" -ge 50 ]; then
    ctx_color="\033[33m"
  else
    ctx_color="\033[32m"
  fi
  if [ -n "$total_input" ] && [ -n "$window_size" ]; then
    used_k=$(echo "$total_input" | awk '{printf "%.0fk", $1/1000}')
    total_k=$(echo "$window_size" | awk '{printf "%.0fk", $1/1000}')
    ctx_str="${model} | ${used_k}/${total_k} (${used_int}%)"
  else
    ctx_str="${model} | Context: ${used_int}%"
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
    five_reset_time=$(TZ=Asia/Seoul date -r "$five_resets" "+%H:%M" 2>/dev/null || true)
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

# --- Combine and print ---
if [ -n "$rate_str" ]; then
  printf "%b%s%b | %s" "$ctx_color" "$ctx_str" "$reset" "$rate_str"
else
  printf "%b%s%b" "$ctx_color" "$ctx_str" "$reset"
fi
