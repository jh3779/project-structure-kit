---
name: profile-from
description: 기존 프로젝트의 폴더 구조에서 새 프로필 뼈대(profile.json + skeleton/ + templates/)를 추출한다. "이 구조를 프로필로 만들어줘", "프로필 추출", "내 프로젝트 구조를 템플릿화", "profile from" 요청 시 사용.
---

# profile-from — 기존 구조에서 프로필 뼈대 추출

CLI: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/skit.py"`

## 절차

1. 원본 폴더와 새 프로필 이름을 확정한다. 이름은 `[A-Za-z0-9._-]`만 허용된다.
2. 실행: `skit.py profile-from <src> <name> [--out <dir>] [--copy <상대경로>...]`
   - 기본 출력은 `~/.claude/structure-profiles/<name>/`(사용자 전역 프로필). 이미 있으면 덮어쓰지 않고 중단한다.
   - 자동 추출은 **폴더 구조(깊이 2)만**이다. 파일 내용은 `--copy`로 지정한 것만 skeleton에 복사한다.
3. 추출 직후 `profile.json`을 열어 직접 채운다:
   - `required_files`: 반드시 있어야 하는 파일
   - `templates_dir`: 프로젝트 안에서 템플릿을 두는 폴더(선택)
   - `doc_types`: 유형별 `template`, `path`(`{nnn}` 번호, `{slug}`, `{date}` 작성일), `id`
   - `slug_case`: `upper_snake`(기본) 또는 `lower_kebab`
4. `templates/`에 템플릿을 넣는다. 맨 위 frontmatter에 `type`과 `requires: [항목1, 항목2|대안]`을 쓴다(항목에 쉼표 금지). 본문에서 `{{id}}`, `{{title}}`, `{{date}}`를 쓸 수 있다.
5. 빈 폴더에 `scaffold --dry-run`으로 시험하고, 원본 프로젝트에는 `check --profile <name>`을 읽기 전용으로 돌려 프로필이 실제 관행과 맞는지 본다.

## 주의

- **skeleton에 개인정보·키·토큰·프로젝트 고유 내용이 섞이지 않았는지 사용자와 확인한다.** 프로필은 다른 프로젝트에 복제된다.
- `requires`는 템플릿의 모든 헤딩이 아니라 지켜야 할 최소 요건만 적는다. 전체 헤딩을 넣으면 실제 문서와 어긋나 ERROR가 쏟아진다.
- 프로필 하나가 늘면 유지 비용도 늘어난다. 실제로 반복해서 쓸 구조만 만든다.
