---
name: scaffold
description: 프로필(폴더 구조 + 스켈레톤 + 문서 템플릿)을 골라 새 프로젝트나 빈 폴더에 구조를 생성한다. 기존 파일은 덮어쓰지 않는다. "구조 만들어줘", "프로젝트 뼈대 생성", "연구 저장소 초기화", "scaffold", "프로필로 폴더 구성" 요청 시 사용.
---

# scaffold — 프로필로 구조 생성

CLI: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/skit.py"` (표준 라이브러리만 사용)

## 절차

1. 프로필 목록 확인: `skit.py profiles` — 탐색 순서는 `$SKIT_PROFILES_DIR` → `~/.claude/structure-profiles/` → 플러그인 내장 `profiles/`. 먼저 나온 이름이 이긴다.
2. 대상 폴더(`--dest`)와 프로필을 사용자에게 한 줄로 확인한다. 요청에 없으면 임의로 고르지 않는다.
3. **항상 `--dry-run`을 먼저** 실행해 생성/유지 목록을 보여준다: `skit.py scaffold <profile> --dest <dir> --dry-run`
4. 사용자가 확인하면 `--dry-run` 없이 실행한다. `--name`으로 프로젝트 이름을 줄 수 있다(기본: 폴더명).
5. 결과(생성 N건, 유지 N건)를 그대로 보고한다. 이미 있던 파일은 "유지"로 표시되며 바뀌지 않는다.

## 동작 규칙

- 대상에 `.structure.json`이 생기며 `add-doc`·`check`가 이 파일로 프로필을 안다.
- `.structure.json`의 `paths`(문서 유형별 경로)와 `templates_dir`로 프로젝트별 구조·템플릿을 덮어쓸 수 있다. 예: `{"profile":"research-vault","paths":{"idea":"docs/ideas/IDEA-{nnn}_{slug}.md"},"templates_dir":".structure/templates"}`
- 템플릿 우선순위: 프로젝트 `templates_dir` → 프로필 내장 `templates/`.
- 스켈레톤의 `*.tmpl`은 `{{project_name}}`, `{{date}}`가 치환되고 `.tmpl`이 제거된다. 그 외 파일은 그대로 복사된다.
- 생성 후 `git init`·커밋·원격 push는 하지 않는다. 사용자가 요청할 때만 한다.
