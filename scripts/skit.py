#!/usr/bin/env python3
"""project-structure-kit CLI (표준 라이브러리만 사용).

구조:
  profiles                      사용 가능한 프로필 목록
  where                         현재 폴더의 프로필·vault·템플릿 위치 확인
  scaffold <profile>            프로필 구조를 대상 폴더에 생성 (기존 파일은 덮어쓰지 않음)
  add-doc <type> --title T      템플릿으로 새 문서 생성 (번호 자동 부여)
  check                         실제 트리가 프로필과 맞는지 점검 (읽기 전용)
  profile-from <src> <name>     기존 프로젝트의 폴더 구조에서 프로필 뼈대를 추출
출처·비용 (vault에 기록; --dest 없으면 .structure.json의 vault를 사용):
  source-add / source-touch     출처를 SOURCES.md·references.csv·references.bib에 같은 ID로 등록·확인일 갱신
  recheck-scan                  확인일이 기준을 넘은 출처·가격 탐지
  pricing-add / cost-calc       API 가격 스냅샷 추가(행 추가만) / 비용 계산
  datasource-add / datasource-summary  데이터셋·API 소스 스냅샷 추가 / 주제별 소스 수·적합도 요약
"""
import argparse
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skit_common import (CONFIG_NAME, NAME_RE, SkitError, find_profile_dir, load_config, load_profile,  # noqa: E402
                         profile_roots, resolve_profile_name, resolve_vault, safe_join, split_frontmatter, today)
from skit_costs import cmd_cost_calc, cmd_pricing_add  # noqa: E402
from skit_datasources import cmd_datasource_add, cmd_datasource_summary  # noqa: E402
from skit_recheck import cmd_recheck_scan  # noqa: E402
from skit_sources import cmd_source_add, cmd_source_touch  # noqa: E402

DEFAULT_IGNORE = {"INDEX.md", "README.md", ".gitkeep", ".DS_Store"}
SCAN_IGNORE = {"node_modules", "__pycache__", "venv", "build", "dist", "target"}
DATE_LABELS = ["확인일", "검토 날짜", "최종검토일", "checked_on"]


# ---------- 경로 패턴 ----------

N_TOKEN = re.compile(r"\{(n+)\}")


def pattern_regex(path):
    """'03_ideas/IDEA-{nnn}_{slug}.md' → 파일명 매칭용 정규식 (디렉터리 부분은 리터럴이어야 함)."""
    dirpart, _, fname = path.rpartition("/")
    if "{" in dirpart:
        raise SkitError(f"디렉터리 부분에는 자리표시자를 쓸 수 없음: {path}")
    out, last = [], 0
    for m in re.finditer(r"\{(n+)\}|\{slug\}|\{date\}", fname):
        out.append(re.escape(fname[last:m.start()]))
        if m.group(1):
            out.append(rf"(?P<n>\d{{{len(m.group(1))},}})")
        elif m.group(0) == "{date}":
            out.append(r"\d{4}-\d{2}-\d{2}")
        else:
            out.append(r"(?P<slug>.+?)")
        last = m.end()
    out.append(re.escape(fname[last:]))
    return dirpart, re.compile("^" + "".join(out) + "$")


def number_width(path):
    m = N_TOKEN.search(path)
    return len(m.group(1)) if m else 0


def slugify(text, case):
    sep = "-" if case == "lower_kebab" else "_"
    slug = re.sub(r"[\W_]+", sep, text, flags=re.UNICODE).strip(sep)
    if not slug:
        raise SkitError(f"제목에서 slug를 만들 수 없음: {text!r} (--slug 지정)")
    return slug.lower() if case == "lower_kebab" else slug.upper()


def render(text, values):
    for k, v in values.items():
        text = text.replace("{{" + k + "}}", str(v))
    return text


def resolve_template(dest, profile, dtype):
    """우선순위: 프로젝트의 templates_dir → 프로필 내장 templates/."""
    dt = profile["doc_types"][dtype]
    fname = dt.get("template")
    if not fname:
        raise SkitError(f"문서 유형 {dtype}에 template이 지정되지 않음")
    tdir = profile.get("templates_dir")
    if tdir:
        p = safe_join(dest, f"{tdir}/{fname}")
        if p.is_file():
            return p
    p = profile["_dir"] / "templates" / fname
    if p.is_file():
        return p
    raise SkitError(f"템플릿 없음: {fname}")


# ---------- 구조 서브커맨드 ----------

def cmd_profiles(args):
    seen = set()
    for root in profile_roots():
        if not root.is_dir():
            continue
        for pj in sorted(root.glob("*/profile.json")):
            name = pj.parent.name
            if name in seen:
                continue
            seen.add(name)
            desc = json.loads(pj.read_text(encoding="utf-8")).get("description", "")
            print(f"{name}\t{desc}\t[{root}]")
    return 0


def cmd_where(args):
    dest = Path(args.dest).expanduser().resolve()
    cfg = load_config(dest)
    print(f"폴더: {dest}")
    if not cfg:
        print(f"{CONFIG_NAME}: 없음")
        return 0
    print(f"profile: {cfg.get('profile')}")
    vault = resolve_vault(dest, cfg)
    if vault:
        print(f"vault: {vault} ({'존재' if vault.is_dir() else '폴더 없음!'})")
    else:
        print("vault: 설정 없음 (이 폴더 자체가 데이터 위치로 쓰임)")
    if cfg.get("templates_dir"):
        print(f"templates_dir: {cfg['templates_dir']}")
    if cfg.get("paths"):
        print(f"paths 덮어쓰기: {', '.join(cfg['paths'])}")
    return 0


def cmd_scaffold(args):
    dest = Path(args.dest).expanduser().resolve()
    cfg = load_config(dest)
    profile = load_profile(args.profile, cfg)
    values = {"project_name": args.name or dest.name, "date": today()}
    created, skipped = [], []

    def put(rel, data_fn):
        target = safe_join(dest, rel)
        if target.exists():
            skipped.append(rel)
            return
        created.append(rel)
        if args.dry_run:
            return
        target.parent.mkdir(parents=True, exist_ok=True)
        data_fn(target)

    for d in profile["dirs"]:
        target = safe_join(dest, d)
        if not target.exists():
            created.append(d + "/")
            if not args.dry_run:
                target.mkdir(parents=True)

    skel = profile["_dir"] / "skeleton"
    if skel.is_dir():
        for src in sorted(p for p in skel.rglob("*") if p.is_file()):
            rel = src.relative_to(skel).as_posix()
            if rel.endswith(".tmpl"):
                rel = rel[:-5]
                put(rel, lambda t, s=src: t.write_text(
                    render(s.read_text(encoding="utf-8"), values), encoding="utf-8"))
            else:
                put(rel, lambda t, s=src: shutil.copy2(s, t))

    tdir = profile.get("templates_dir")
    tpl_src = profile["_dir"] / "templates"
    if tdir and tpl_src.is_dir():
        for src in sorted(p for p in tpl_src.glob("*") if p.is_file()):
            put(f"{tdir}/{src.name}", lambda t, s=src: shutil.copy2(s, t))

    if not args.dry_run:
        for d in profile["dirs"]:
            target = safe_join(dest, d)
            if target.is_dir() and not any(target.iterdir()):
                (target / ".gitkeep").write_text("", encoding="utf-8")
    put(CONFIG_NAME, lambda t: t.write_text(
        json.dumps({"profile": args.profile}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"))

    tag = "[dry-run] " if args.dry_run else ""
    print(f"{tag}프로필 {args.profile} → {dest}")
    print(f"{tag}생성 {len(created)}건, 건너뜀(이미 존재) {len(skipped)}건")
    for r in created:
        print(f"  + {r}")
    for r in skipped:
        print(f"  = {r} (유지)")
    return 0


def existing_numbers(dest, path):
    dirpart, rx = pattern_regex(path)
    base = safe_join(dest, dirpart) if dirpart else dest.resolve()
    nums = []
    if base.is_dir():
        for f in base.iterdir():
            m = rx.match(f.name)
            if f.is_file() and m and "n" in rx.groupindex:
                nums.append((int(m.group("n")), f.name))
    return nums


def cmd_add_doc(args):
    dest = Path(args.dest).expanduser().resolve()
    cfg = load_config(dest)
    profile = load_profile(resolve_profile_name(dest, cfg, args.profile), cfg)
    if args.type not in profile["doc_types"]:
        raise SkitError(f"문서 유형 {args.type} 없음. 가능: {', '.join(profile['doc_types'])}")
    dt = profile["doc_types"][args.type]
    path = dt["path"]
    values = {"title": args.title, "date": today()}

    width = number_width(path)
    if width:
        nums = [n for n, _ in existing_numbers(dest, path)]
        n = (max(nums) + 1) if nums else 1
        values["n"] = str(n).zfill(width)
        path = N_TOKEN.sub(values["n"], path)
        if dt.get("id"):
            values["id"] = N_TOKEN.sub(values["n"], dt["id"])
    if "{date}" in path:  # 작성일(오늘) — 기록 문서의 날짜 접미/접두 (예: MEETING_MINUTES_2026-07-12_PROGRAMMING.md)
        path = path.replace("{date}", values["date"])
    if "{slug}" in path:
        slug = args.slug or slugify(args.title, profile.get("slug_case", "upper_snake"))
        values["slug"] = slug
        path = path.replace("{slug}", slug)

    target = safe_join(dest, path)
    if target.exists():
        raise SkitError(f"이미 존재: {path} (덮어쓰지 않음)")
    _, body = split_frontmatter(resolve_template(dest, profile, args.type).read_text(encoding="utf-8"))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render(body, values), encoding="utf-8")
    print(f"생성: {path}")
    print("알림: INDEX 같은 목록 문서는 자동 갱신하지 않습니다. 필요하면 직접 추가하세요.")
    return 0


def headings_of(text):
    return [re.sub(r"\s+", " ", m.group(1)).strip() for m in re.finditer(r"^#{1,6}\s+(.*)$", text, re.M)]


def _alts(req):
    return [a.strip() for a in req.split("|") if a.strip()]


def cmd_check(args):
    dest = Path(args.dest).expanduser().resolve()
    cfg = load_config(dest)
    profile = load_profile(resolve_profile_name(dest, cfg, args.profile), cfg)
    findings = []  # (level, message)

    for d in profile["dirs"]:
        if not safe_join(dest, d).is_dir():
            findings.append(("ERROR", f"폴더 없음: {d}/"))
    for f in profile["required_files"]:
        if not safe_join(dest, f).is_file():
            findings.append(("ERROR", f"필수 파일 없음: {f}"))

    ignore = DEFAULT_IGNORE | set(profile.get("ignore", []))
    date_rx = re.compile(rf"(?:{'|'.join(map(re.escape, DATE_LABELS))})\s*\*{{0,2}}\s*[:：]\s*\*{{0,2}}\s*\d{{4}}-\d{{2}}-\d{{2}}")
    checked = 0
    for dtype, dt in profile["doc_types"].items():
        try:
            tpl = resolve_template(dest, profile, dtype)
        except SkitError as e:
            findings.append(("ERROR", f"[{dtype}] {e}"))
            continue
        meta, _ = split_frontmatter(tpl.read_text(encoding="utf-8"))
        if "requires" not in meta:  # 프로젝트 템플릿에 frontmatter가 없으면 프로필 내장 템플릿 기준
            builtin = profile["_dir"] / "templates" / dt.get("template", "")
            meta = split_frontmatter(builtin.read_text(encoding="utf-8"))[0] if builtin.is_file() else {}
        requires = meta.get("requires") or []
        requires_text = meta.get("requires_text") or []

        dirpart, rx = pattern_regex(dt["path"])
        base = safe_join(dest, dirpart) if dirpart else dest
        if not base.is_dir():
            continue
        seen_n = {}
        for f in sorted(base.iterdir()):
            if not f.is_file() or f.name in ignore or f.name.endswith("_TEMPLATE.md"):
                continue
            m = rx.match(f.name)
            if not m:
                continue
            checked += 1
            rel = f"{dirpart}/{f.name}" if dirpart else f.name
            if "n" in rx.groupindex:
                seen_n.setdefault(int(m.group("n")), []).append(f.name)
            body = f.read_text(encoding="utf-8")
            heads = headings_of(body)
            for req in requires:  # 'A|B' = 둘 중 하나의 헤딩 문구가 포함되면 통과
                if not any(a in h for h in heads for a in _alts(req)):
                    findings.append(("ERROR", f"{rel}: 필수 섹션 없음 '{req}' ({dtype})"))
            for req in requires_text:  # 본문 어디든 문구가 있으면 통과
                if not any(a in body for a in _alts(req)):
                    findings.append(("ERROR", f"{rel}: 필수 문구 없음 '{req}' ({dtype})"))
            if dt.get("require_date") and not date_rx.search(body):
                findings.append(("WARN", f"{rel}: 확인일 표기 없음 ('확인일: YYYY-MM-DD' 등) ({dtype})"))
        for n, names in seen_n.items():
            if len(names) > 1:
                findings.append(("ERROR", f"[{dtype}] 번호 {n} 중복: {', '.join(names)}"))
        if seen_n:
            missing = sorted(set(range(1, max(seen_n) + 1)) - set(seen_n))
            if missing:
                findings.append(("WARN", f"[{dtype}] 번호 결번: {', '.join(map(str, missing))}"))

    errors = sum(1 for lv, _ in findings if lv == "ERROR")
    warns = len(findings) - errors
    print(f"프로필 {profile['name']} 점검: 문서 {checked}건 검사, ERROR {errors}, WARN {warns}")
    for lv, msg in findings:
        print(f"  [{lv}] {msg}")
    return 1 if errors else 0


def cmd_profile_from(args):
    src = Path(args.src).expanduser().resolve()
    if not src.is_dir():
        raise SkitError(f"폴더가 아님: {src}")
    if not NAME_RE.match(args.name):
        raise SkitError(f"잘못된 프로필 이름: {args.name!r}")
    out = Path(args.out).expanduser() if args.out else Path.home() / ".claude" / "structure-profiles" / args.name
    if out.exists():
        raise SkitError(f"이미 존재: {out} (덮어쓰지 않음)")

    dirs = []
    for top in sorted(p for p in src.iterdir() if p.is_dir()):
        if top.name.startswith(".") or top.name in SCAN_IGNORE:
            continue
        dirs.append(top.name)
        for sub in sorted(p for p in top.iterdir() if p.is_dir()):
            if not sub.name.startswith(".") and sub.name not in SCAN_IGNORE:
                dirs.append(f"{top.name}/{sub.name}")

    (out / "skeleton").mkdir(parents=True)
    (out / "templates").mkdir()
    copied = []
    for rel in args.copy or []:
        s = safe_join(src, rel)
        if not s.is_file():
            raise SkitError(f"--copy 대상이 파일이 아님: {rel}")
        t = safe_join(out / "skeleton", rel)
        t.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(s, t)
        copied.append(rel)

    profile = {
        "name": args.name,
        "description": f"{src.name} 구조에서 추출 ({today()}). required_files/doc_types는 직접 채울 것.",
        "dirs": dirs,
        "required_files": [],
        "templates_dir": "",
        "doc_types": {},
    }
    (out / "profile.json").write_text(json.dumps(profile, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"프로필 뼈대 생성: {out}")
    print(f"  폴더 {len(dirs)}개 기록, 스켈레톤 복사 {len(copied)}개")
    print("다음 단계: profile.json의 required_files / doc_types를 채우고 templates/에 템플릿을 추가하세요.")
    print("          개인정보·비밀값·프로젝트 고유 내용이 skeleton에 섞이지 않았는지 확인하세요.")
    return 0


# ---------- 파서 ----------

def build_parser():
    ap = argparse.ArgumentParser(prog="skit", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    profile_help = f"{CONFIG_NAME}가 없을 때 사용할 프로필"
    dest_help = "데이터 위치(기본: 현재 폴더의 .structure.json에 적힌 vault, 없으면 현재 폴더)"

    sub.add_parser("profiles").set_defaults(fn=cmd_profiles)

    p = sub.add_parser("where")
    p.add_argument("--dest", default=".")
    p.set_defaults(fn=cmd_where)

    p = sub.add_parser("scaffold")
    p.add_argument("profile")
    p.add_argument("--dest", default=".")
    p.add_argument("--name", help="README 등에 쓸 프로젝트 이름 (기본: 대상 폴더명)")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(fn=cmd_scaffold)

    p = sub.add_parser("add-doc")
    p.add_argument("type")
    p.add_argument("--title", required=True)
    p.add_argument("--slug")
    p.add_argument("--dest", default=".")
    p.add_argument("--profile", help=profile_help)
    p.set_defaults(fn=cmd_add_doc)

    p = sub.add_parser("check")
    p.add_argument("--dest", default=".")
    p.add_argument("--profile", help=profile_help)
    p.set_defaults(fn=cmd_check)

    p = sub.add_parser("profile-from")
    p.add_argument("src")
    p.add_argument("name")
    p.add_argument("--out")
    p.add_argument("--copy", nargs="*", help="src 기준 상대경로 파일을 스켈레톤에 그대로 복사")
    p.set_defaults(fn=cmd_profile_from)

    # --- 출처 ---
    p = sub.add_parser("source-add")
    p.add_argument("--title", required=True)
    p.add_argument("--url", required=True)
    p.add_argument("--type", required=True, help="PEER_REVIEWED / PREPRINT / OFFICIAL_DOC / VENDOR_CLAIM / OFFICIAL_NEWS / REPOSITORY")
    p.add_argument("--date", required=True, help="발표/자료 시기 (예: 2024, 2026-08-17, 2025-present)")
    p.add_argument("--purpose", required=True, help="SOURCES.md의 '참고 목적'")
    p.add_argument("--summary", help="CSV summary (기본: purpose)")
    p.add_argument("--validation", help="CSV availability_or_validation (기본: 독립 재현 주장 없음 문구)")
    p.add_argument("--checked", help="접근·확인일 YYYY-MM-DD (기본: 오늘)")
    p.add_argument("--bibkey")
    p.add_argument("--dest", help=dest_help)
    p.add_argument("--profile", help=profile_help)
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(fn=cmd_source_add)

    p = sub.add_parser("source-touch")
    p.add_argument("ids", nargs="+", help="예: S-001 S-002")
    p.add_argument("--date", help="확인일 YYYY-MM-DD (기본: 오늘)")
    p.add_argument("--note", help="availability_or_validation을 이 문구로 교체")
    p.add_argument("--append-note", help="availability_or_validation 기존 문구 뒤에 '; 문구'로 덧붙임 (확인 수준 기록용)")
    p.add_argument("--dest", help=dest_help)
    p.add_argument("--profile", help=profile_help)
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(fn=cmd_source_touch)

    p = sub.add_parser("recheck-scan")
    p.add_argument("--days", type=int, help="출처 기준 일수 (기본: 프로필 recheck_days.sources=90)")
    p.add_argument("--pricing-days", type=int, help="가격 기준 일수 (기본: 프로필 recheck_days.pricing=30)")
    p.add_argument("--datasource-days", type=int, help="데이터 소스 기준 일수 (기본: 프로필 recheck_days.datasources=90)")
    p.add_argument("--strict", action="store_true", help="대상이 있으면 종료 코드 1")
    p.add_argument("--dest", help=dest_help)
    p.add_argument("--profile", help=profile_help)
    p.set_defaults(fn=cmd_recheck_scan)

    # --- 데이터 소스 ---
    p = sub.add_parser("datasource-add", help="데이터셋·API 소스 스냅샷 추가 (행 추가만)")
    p.add_argument("--name", required=True)
    p.add_argument("--provider", required=True)
    p.add_argument("--kind", required=True, help="DATASET / API / BENCHMARK / CORPUS")
    p.add_argument("--url", required=True)
    p.add_argument("--source-id", required=True, help="이 소스의 문서 페이지를 source-add로 등록한 S-###")
    p.add_argument("--access", required=True, help="OPEN / KEY / PAID / RESTRICTED / UNKNOWN")
    p.add_argument("--license", required=True, help="라이선스명 (모르면 UNKNOWN)")
    p.add_argument("--commercial-use", default="UNKNOWN", help="YES / NO / UNKNOWN")
    p.add_argument("--human-or-bio", required=True, help="사람·생체 데이터 포함? YES / NO / UNKNOWN")
    p.add_argument("--pii-risk", default="UNKNOWN", help="NONE / LOW / HIGH / UNKNOWN")
    p.add_argument("--probed", required=True, help="NONE(문서만) / META(메타 조회) / SAMPLE(소량 조회·내려받기)")
    p.add_argument("--verdict", required=True, help="FIT / PARTIAL / UNFIT / UNKNOWN (해당 주제 기준)")
    p.add_argument("--evidence", required=True, help="VERIFIED(직접 조회) / REPORTED(제공자 문서) / UNKNOWN")
    p.add_argument("--topic", default="", help="TOPIC-###, IDEA-### 등 (여러 개는 ;로 구분)")
    p.add_argument("--modality", default="", help="text / timeseries / tabular / image ...")
    p.add_argument("--n-records", help="레코드 수(정수). 모르면 생략")
    p.add_argument("--size-note", default="")
    p.add_argument("--time-span", default="")
    p.add_argument("--update-freq", default="")
    p.add_argument("--rate-limit", default="")
    p.add_argument("--checked-on", help="확인일 YYYY-MM-DD (기본: 오늘)")
    p.add_argument("--ds-id", help="기존 소스의 새 스냅샷일 때 DS-###를 직접 지정 (기본: 이름+제공자로 자동)")
    p.add_argument("--notes", default="")
    p.add_argument("--dest", help=dest_help)
    p.add_argument("--profile", help=profile_help)
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(fn=cmd_datasource_add)

    p = sub.add_parser("datasource-summary", help="주제별 데이터 소스 수·적합도·규모 요약")
    p.add_argument("--topic", help="이 주제 태그를 가진 소스만 (예: TOPIC-001)")
    p.add_argument("--need-n", type=int, help="필요 표본 수(가정값). 각 소스의 n과 비교만 한다")
    p.add_argument("--dest", help=dest_help)
    p.add_argument("--profile", help=profile_help)
    p.set_defaults(fn=cmd_datasource_summary)

    # --- 비용 ---
    p = sub.add_parser("pricing-add")
    p.add_argument("--provider", required=True)
    p.add_argument("--model", required=True)
    p.add_argument("--input-per-mtok", required=True, help="입력 100만 토큰당 가격")
    p.add_argument("--output-per-mtok", required=True, help="출력 100만 토큰당 가격")
    p.add_argument("--cached-input-per-mtok")
    p.add_argument("--batch-discount-pct")
    p.add_argument("--currency", default="USD")
    p.add_argument("--context-window", help="토큰 수(정수)")
    p.add_argument("--source-id", required=True, help="SOURCES.md에 등록된 S-###")
    p.add_argument("--effective-date", required=True, help="가격 적용일 YYYY-MM-DD")
    p.add_argument("--checked-on", help="확인일 YYYY-MM-DD (기본: 오늘)")
    p.add_argument("--notes", default="")
    p.add_argument("--dest", help=dest_help)
    p.add_argument("--profile", help=profile_help)
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(fn=cmd_pricing_add)

    p = sub.add_parser("cost-calc")
    p.add_argument("--model", action="append", required=True, help="provider:model (여러 번 지정 가능)")
    p.add_argument("--in-tokens", type=int, required=True, help="요청당 캐시 미적중 입력 토큰")
    p.add_argument("--cached-in-tokens", type=int, default=0, help="요청당 캐시 적중 입력 토큰")
    p.add_argument("--out-tokens", type=int, required=True, help="요청당 출력 토큰")
    p.add_argument("--requests", type=int, default=1)
    p.add_argument("--success-rate", help="성공률 가정값 (0 초과 1 이하)")
    p.add_argument("--as-of", help="이 날짜 이전 적용 스냅샷 사용 (기본: 오늘)")
    p.add_argument("--dest", help=dest_help)
    p.add_argument("--profile", help=profile_help)
    p.set_defaults(fn=cmd_cost_calc)
    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        return args.fn(args)
    except SkitError as e:
        print(f"오류: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
