---
name: structure-check
description: 실제 폴더·문서가 프로필과 맞는지 기계적으로 점검한다(폴더/필수 파일 존재, 문서 필수 섹션, 번호 중복·결번). 읽기 전용. "구조 점검", "프로필 준수 확인", "템플릿대로 썼는지", "structure check" 요청 시 사용. 설계 품질 판단은 structure-audit 스킬의 일이다.
---

# structure-check — 프로필 준수 점검 (읽기 전용)

CLI: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/skit.py"`

## 절차

1. `skit.py check [--dest <dir>] [--profile <name>]` 실행. `.structure.json`이 없으면 `--profile`이 필요하다.
2. 출력의 ERROR/WARN을 **근거와 함께** 그대로 보고한다(어떤 파일의 어떤 섹션인지). 결론만 요약하지 않는다.
3. 종료 코드: ERROR가 있으면 1, 없으면 0.

## 판정 기준

- **ERROR**: 폴더·필수 파일 없음, 문서에 필수 섹션(`requires`) 없음, 같은 번호 중복.
- **WARN**: 번호 결번, 프로필이 `require_date`를 지정한 문서 유형(tech, prior-art)의 확인일 표기 누락(`확인일:`·`검토 날짜:`·`최종검토일:`·`checked_on:` 뒤에 `YYYY-MM-DD`).
- `requires`는 템플릿 frontmatter의 **최소 요건**이다. 항목은 헤딩에 문구가 포함되면 통과하며, `A|B`는 둘 중 하나면 통과한다. `requires_text`는 헤딩이 아니라 본문 어디든 문구가 있으면 통과한다(예: topic의 `측정 지표`, `베이스라인`, `반증 조건` 열 이름). 프로젝트 템플릿에 `requires`가 없으면 프로필 내장 템플릿 기준을 쓴다.
- 확인일 WARN을 없애려고 **실제로 확인하지 않은 문서에 날짜를 적지 않는다.** 날짜는 그 문서를 1차 자료와 대조한 날(`tech-research` 재검증)에만 적는다.

## 해석할 때 주의

- ERROR는 "형식이 프로필과 다르다"는 뜻이지 내용이 틀렸다는 뜻이 아니다. 헤딩 이름만 다른 경우일 수 있으니, 문서를 열어 확인한 뒤 (a) 문서를 고칠지 (b) 템플릿 `requires`에 대안을 추가할지를 사용자에게 제안한다. **통과시키려고 `requires`를 말없이 느슨하게 바꾸지 않는다.**
- 헤딩으로 검증할 수 없는 규칙(예: 출처 2개 이상, 주장 상태 라벨)은 이 스킬의 범위가 아니다. 필요하면 별도로 본문을 읽어 확인한다.
- 구조의 설계 타당성 판단은 `structure-audit`, 인용의 file:line 정합성은 `doc-drift-check`가 맡는다.
