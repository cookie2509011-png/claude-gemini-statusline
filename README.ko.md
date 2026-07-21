# Claude & Antigravity CLI 상태 표시줄 (Statusline)

개발자용 AI CLI 도구를 위한 실시간 가벼운 모니터링 도구입니다. **Claude Code** (`claude`)와 **Antigravity CLI** (`gemini`) 모두에 대해 색상으로 구분된 컨텍스트 창 사용량 및 사용 제한 표시를 제공합니다.

![Statusline Preview](statusline_preview.png)

---

## 주요 기능

- **듀얼 지원:** Claude Code의 커스텀 `statusline-command` 훅을 지원하며, Antigravity CLI(Gemini) 사용 시 로컬 로그를 분석하여 자동으로 세션을 추적합니다.
- **페이스 계산 지능 (`p:XX%`):** 요율 제한 윈도우가 경과된 시간 대비 실제 소모한 토큰 비율을 계산하여(Claude 한정), 오버페이스로 한도에 도달할 위험이 있을 때 색상(초록/노랑/빨강)으로 시각 경고를 제공합니다.
- **색상 구분 상태:** 사용량 및 요율 한도 기준에 따라 터미널에 즉각적인 시각적 피드백을 제공합니다.
- **Effort 배지:** 현재 추론 강도(`[medium]`)를 표시하며, 파랑(low) → 초록(medium) → 노랑(high) → 주황(xhigh) → 빨강(max) 순으로 색이 바뀝니다.
- **세션 비용 및 소요 시간:** 우측 흐린 회색 영역에 현재 세션 누적 비용(`$3.43`), 경과 시간(`1h15m`), 마지막 활동 시각(`@9:20`)을 표시합니다.
- **사용량 로깅:** 매 갱신마다 Claude 설정 디렉토리의 `usage_history.jsonl`에 샘플을 기록하여 나중에 그래프로 분석할 수 있습니다.
- **크로스 플랫폼:** macOS, Linux, Windows에서 모두 동작합니다. 파이썬 구현체는 외부 의존성이 없으며 Windows 경로 구분자(`\`)와 콘솔 색상 모드를 자동 처리하고, 쉘 구현체는 BSD와 GNU coreutils를 모두 지원합니다.
- **두 가지 구현체 제공:** 가벼운 쉘 스크립트(`statusline.sh`)와 전체 기능을 갖춘 파이썬 스크립트(`statusline.py`)가 모두 포함되어 있습니다.

---

## 작동 방식

1. **Claude Code:** Claude Code는 표준 입력(`stdin`)을 통해 실시간 세션 메타데이터(JSON)를 스크립트로 전달합니다.
2. **Antigravity / Gemini CLI:** 표준 입력으로 JSON 데이터가 들어오지 않거나 Gemini 모델을 실행할 때, 스크립트는 로컬 파일인 `~/.gemini/antigravity-cli/history.jsonl` 데이터베이스를 자동으로 파싱하여 일일 사용량을 계산합니다.

---

## Google AI / Gemini CLI 요율 제한 (Rate Limits)

Google for Developers 공식 문서에 따른 Gemini CLI 및 개발자 에이전트 인터페이스의 일일 요청 쿼터 구조는 다음과 같습니다:

| 등급 (Tier) | 분당 요청 수 (RPM) | 일일 최대 요청 수 (RPD) |
| :--- | :---: | :---: |
| 무료 등급 (개인용) | 60 | 1,000 |
| **Google AI Pro** (기본값) | 120 | **1,500** |
| Google AI Ultra | 120 | 2,000 |
| 표준 (Standard) | 120 | 1,500 |
| 엔터프라이즈 (Enterprise) | 120 | 2,000 |

*출처: [Google Cloud Gemini 할당량 및 제한사항](https://docs.cloud.google.com/gemini/docs/quotas?hl=ko)*

*   **Google AI Pro 기본 적용:** 본 스크립트는 현재 기본값으로 **Google AI Pro** 등급 한도인 **일일 1,500회**를 분모로 사용하여 비율을 산출합니다.
*   **요금제 동적 자동 감지:** 향후 배포 버전에서 CLI의 JSON 페이로드로부터 `"plan_tier"` 값을 실시간 분석하여 계정 등급(1,000회 / 1,500회 / 2,000회)에 맞게 일일 한도를 자동으로 확장하도록 설계되어 있습니다.

---

## 설치 및 설정

### 1. 저장소 클론
원하는 디렉토리에 이 프로젝트를 클론합니다:
```bash
git clone https://github.com/cookie2509011-png/claude-antigravity-statusline.git
cd claude-antigravity-statusline
chmod +x statusline.py statusline.sh
```

### 2. Claude Code / Gemini CLI 설정
상태 표시줄을 연동하려면 전역 CLI 설정 파일(예: `~/.claude/settings.json` 또는 `~/.gemini/antigravity-cli/settings.json`)에 아래 설정을 추가합니다:

```json
{
  "statusLine": {
    "type": "command",
    "command": "python3 /absolute/path/to/claude-antigravity-statusline/statusline.py"
  }
}
```

### Windows 사용자

Windows에서는 **파이썬 구현체(`statusline.py`)를 사용하세요.** `statusline.sh`는
`jq`와 POSIX `date`/`stat`에 의존하므로 cmd.exe / PowerShell에서는 동작하지 않습니다.

`%USERPROFILE%\.claude\settings.json`에 설정할 때 **JSON에서는 역슬래시를 두 번
써야 합니다**(`\\`). 슬래시(`/`)를 써도 Windows에서 정상 동작합니다:

```json
{
  "statusLine": {
    "type": "command",
    "command": "python C:\\Users\\사용자명\\claude-antigravity-statusline\\statusline.py"
  }
}
```

```json
{
  "statusLine": {
    "type": "command",
    "command": "python C:/Users/사용자명/claude-antigravity-statusline/statusline.py"
  }
}
```

참고 사항:
- Windows에는 `python3` 심볼릭 링크가 없는 경우가 많으므로 `python`으로 실행하세요.
- 구버전 콘솔(`conhost.exe`)에서도 색이 깨지지 않도록 스크립트가 ANSI 모드를 자동으로 켭니다. Windows Terminal은 별도 설정이 필요 없습니다.
- Git Bash / MSYS2 / WSL 환경이라면 `statusline.sh`도 사용할 수 있습니다. GNU coreutils를 자동 감지하고 `cygpath`로 Windows 경로를 변환합니다.
- Claude 설정 폴더를 다른 위치에 두었다면 `CLAUDE_CONFIG_DIR` 환경변수를 인식합니다.

### 3. tmux 상태 표시줄 연동 (선택 사항)
사용 통계를 `tmux` 상태 표시줄에 실시간으로 띄우고 싶다면, `~/.tmux.conf`에 아래 설정을 추가합니다:

```tmux
set -g status-right "#(python3 /absolute/path/to/claude-antigravity-statusline/statusline.py)"
```

---

## 시각적 형식 설명

### 공통 영역:
- **`59k/1049k (6%)`** – 현재 컨텍스트 창에서 사용된 토큰 수 / 전체 컨텍스트 창 용량.

### Claude 전용 영역:
- **`5h:12% (p:8%, ~03:40)`** – 5시간 롤링 요청 사용률. `p:8%`는 5시간 시간 윈도우 중 8%가 지났음을 나타냅니다. `~03:40`은 한도가 리셋되는 예상 시각입니다.
- **`7d:2% (p:1%)`** – 경과 시간에 대비한 7일 롤링 사용률.

- **`[medium]`** – 현재 적용 중인 추론 강도(effort). 파랑 `low`, 초록 `medium`, 노랑 `high`, 주황 `xhigh`, 빨강 `max`.
- **`$3.43 · 1h15m (@9:20)`** – 세션 누적 비용(USD), 세션 경과 시간, 마지막으로 기록이 갱신된 시각.

### Gemini/Antigravity 전용 영역:
- **`24h:82/1500 (5.5%)`** – 24시간 롤링 요청 사용량. 최근 24시간 동안 소모한 실제 호출 횟수(`82`), 일일 총 제한량(`1500`), 백분율(`5.5%`)을 보여줍니다.

**색상 기준:**
- <span style="color:green">**초록 (Green)**</span>: 사용량이 시간 대비 안전선 이하인 상태 (Gemini의 경우 사용률 50% 미만).
- <span style="color:yellow">**노랑 (Yellow)**</span>: 사용량이 페이스 대비 다소 초과된 상태 (Gemini의 경우 사용률 50% ~ 80% 사이).
- <span style="color:red">**빨강 (Red)**</span>: 사용량이 심각하게 초과되었거나 한도 소진 직전인 상태 (컨텍스트 창 >80% 소모 또는 쿼터 >80% 소모).

---

## 라이선스

본 프로젝트는 MIT 라이선스에 따라 라이선스가 부여됩니다.
