#!/usr/bin/env bash
# check-branch.sh — pre-push 브랜치 검증 (2개 모드)
#
# Usage:
#   bash scripts/check-branch.sh no-main-push   # main/master/DEFAULT_BRANCH 직접 push 차단
#   bash scripts/check-branch.sh name           # 브랜치명 정규식 검증
#
# 기본 브랜치가 main/master가 아니면 환경변수 DEFAULT_BRANCH로 알려 준다.

set -euo pipefail

DEFAULT_BRANCH="${DEFAULT_BRANCH:-main}"
TYPES="feat|fix|test|refactor|docs|research|data|chore|remove|art"   # 커밋 메시지 검사(check-commit-msg.sh)와 같아야 한다

MODE="${1:-}"
BRANCH=$(git rev-parse --abbrev-ref HEAD)

is_default() { [[ "$BRANCH" == "main" || "$BRANCH" == "master" || "$BRANCH" == "$DEFAULT_BRANCH" ]]; }

case "$MODE" in
  no-main-push)
    if is_default; then
      echo "❌ $BRANCH 브랜치에 직접 push 금지."
      echo "   새 브랜치를 만드세요: git switch -c <type>/<name>"
      exit 1
    fi
    ;;

  name)
    # 기본 브랜치는 no-main-push에서 이미 차단되므로 여기서는 통과
    if is_default; then
      exit 0
    fi
    PATTERN="^(${TYPES})/[a-z0-9][a-z0-9-]*$"
    if ! echo "$BRANCH" | grep -Eq "$PATTERN"; then
      echo "❌ 브랜치명 '$BRANCH'이 규칙을 위반합니다."
      echo "   올바른 형식: feat/my-feature, fix/bug-name, art/hero-turnaround 등"
      echo "   허용 type: ${TYPES//|/ | }"
      echo "   브랜치 이름 변경: git branch -m <type>/<올바른-이름>"
      exit 1
    fi
    ;;

  *)
    echo "❌ Usage: $0 {no-main-push|name}"
    exit 2
    ;;
esac
