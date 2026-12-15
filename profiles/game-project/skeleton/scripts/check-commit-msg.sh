#!/usr/bin/env bash
# check-commit-msg.sh — Conventional Commits 형식 검증
#
# Usage: bash scripts/check-commit-msg.sh <commit-msg-file>
#
# lefthook의 commit-msg 훅에서 호출된다.

set -euo pipefail

MSG_FILE="${1:-}"

if [[ -z "$MSG_FILE" || ! -f "$MSG_FILE" ]]; then
  echo "❌ 커밋 메시지 파일을 찾을 수 없습니다: ${MSG_FILE}"
  exit 1
fi

FIRST_LINE=$(head -n1 "$MSG_FILE")

# 빈 첫 줄은 통과 (git이 중단 처리)
if [[ -z "$FIRST_LINE" ]]; then
  exit 0
fi

# merge/revert 커밋은 통과 (git이 자동 생성하는 영어 메시지)
case "$FIRST_LINE" in
  "Merge "*|"Revert "*) exit 0 ;;
esac

# 허용 type은 check-branch.sh의 TYPES와 같아야 한다. 한글 메시지도 허용한다.
PATTERN="^(feat|fix|test|refactor|docs|research|data|chore|remove|art)(\(.+\))?!?: .+"
if ! echo "$FIRST_LINE" | grep -Eq "$PATTERN"; then
  echo "❌ 커밋 메시지가 Conventional Commits 형식이 아닙니다."
  echo "   첫 줄: $FIRST_LINE"
  echo ""
  echo "   올바른 예 (한글/영문/혼용 모두 허용):"
  echo "     feat: 기본 적 AI 이동 구현"
  echo "     fix(api): null 응답 처리 오류 수정"
  echo "     docs: QA 테스트 플랜 추가"
  echo "     refactor!: 전체 API 구조 개선 (breaking change)"
  exit 1
fi
