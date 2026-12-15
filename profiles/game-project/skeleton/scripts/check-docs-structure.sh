#!/usr/bin/env bash
# check-docs-structure.sh — docs 구조 점검 (project-structure-kit의 `skit.py check`)
#
# pre-push 훅에서 호출된다. 이 저장소에 .structure.json 이 있고 키트가 설치돼 있을 때만 검사한다.
# 키트를 못 찾으면 push를 막지 않고 건너뛴다(키트가 없는 팀원 환경 보호).
#
# 키트 위치: 환경변수 SKIT_PY → 플러그인 캐시(~/.claude/plugins/cache/project-structure-kit/...)
# 키트 설치: claude plugin marketplace add jh3779/project-structure-kit
#            claude plugin install project-structure-kit@project-structure-kit

set -euo pipefail

ROOT=$(git rev-parse --show-toplevel)

if [[ ! -f "$ROOT/.structure.json" ]]; then
  echo "ℹ️  .structure.json 없음 — docs 구조 점검을 건너뜁니다."
  exit 0
fi

SKIT="${SKIT_PY:-}"
if [[ -z "$SKIT" ]]; then
  SKIT=$(ls -1d "$HOME"/.claude/plugins/cache/project-structure-kit/project-structure-kit/*/scripts/skit.py 2>/dev/null | sort -V | tail -n1 || true)
fi

if [[ -z "$SKIT" || ! -f "$SKIT" ]]; then
  echo "⚠️  project-structure-kit(skit.py)를 찾지 못해 docs 구조 점검을 건너뜁니다."
  echo "   설치하거나 SKIT_PY=/경로/scripts/skit.py 를 지정하세요."
  exit 0
fi

python3 "$SKIT" check --dest "$ROOT"
