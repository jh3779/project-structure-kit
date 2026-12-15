"""데이터 소스(데이터셋·API) 레지스트리. 행 추가만 하는 스냅샷 방식이며 가격(PRICING.csv)과 같은 원칙을 따른다.

적합성 판정(verdict)에는 정직성 규칙이 걸려 있다:
- 사람·생체 데이터(human_or_bio_data=YES)나 개인정보 위험 HIGH는 FIT가 될 수 없다 (AGENTS.md 9번).
- FIT는 접근·라이선스·사람/생체 여부가 모두 확인된 경우에만, 근거 상태가 UNKNOWN이 아닐 때만 가능하다.
- evidence=VERIFIED는 우리가 직접 조회(probed=META/SAMPLE)했을 때만 쓸 수 있다.
"""
import csv
import datetime
import io
import re

from skit_common import (SkitError, load_data_profile, parse_date, require_profile_section, safe_join,
                         single_line, today)
from skit_sources import load_sources, read_text_meta, write_text_meta

FIELDS = ["ds_id", "name", "provider", "kind", "url", "source_id", "topic", "modality", "access", "license",
          "commercial_use", "n_records", "size_note", "time_span", "update_freq", "rate_limit",
          "human_or_bio_data", "pii_risk", "probed", "verdict", "evidence", "checked_on", "notes"]

DEFAULT_ENUMS = {
    "kind": ["DATASET", "API", "BENCHMARK", "CORPUS"],
    "access": ["OPEN", "KEY", "PAID", "RESTRICTED", "UNKNOWN"],
    "commercial_use": ["YES", "NO", "UNKNOWN"],
    "human_or_bio_data": ["YES", "NO", "UNKNOWN"],
    "pii_risk": ["NONE", "LOW", "HIGH", "UNKNOWN"],
    "probed": ["NONE", "META", "SAMPLE"],
    "verdict": ["FIT", "PARTIAL", "UNFIT", "UNKNOWN"],
    "evidence": ["VERIFIED", "REPORTED", "UNKNOWN"],
}
ID_RE = re.compile(r"^DS-(\d+)$")


def registry_path(dest, profile):
    section = require_profile_section(profile, "datasources")
    return safe_join(dest, section["csv"])


def enums_of(profile):
    merged = dict(DEFAULT_ENUMS)
    merged.update((profile.get("datasources") or {}).get("enums") or {})
    return merged


def read_registry(path):
    if not path.is_file():
        raise SkitError(f"데이터 소스 레지스트리 없음: {path} (scaffold 또는 경로 확인)")
    text, _, _ = read_text_meta(path)
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != FIELDS:
        raise SkitError(f"DATASOURCES.csv 헤더가 예상과 다름: {reader.fieldnames}")
    return list(reader)


def latest_snapshots(rows):
    """ds_id별 가장 최근(checked_on) 스냅샷."""
    latest = {}
    for r in rows:
        cur = latest.get(r["ds_id"])
        if cur is None or r["checked_on"] >= cur["checked_on"]:
            latest[r["ds_id"]] = r
    return latest


def _enum(enums, key, value):
    value = (value or "").strip().upper()
    if value not in enums[key]:
        raise SkitError(f"{key} 값 오류: {value!r}. 가능: {', '.join(enums[key])}")
    return value


def cmd_datasource_add(args):
    dest, _, profile = load_data_profile(args.dest, args.profile)
    enums = enums_of(profile)
    name = single_line(args.name, "name")
    provider = single_line(args.provider, "provider")
    if not name or not provider:
        raise SkitError("name, provider는 비울 수 없음")
    for label, val in (("name", name), ("provider", provider)):
        if "\n" in val:
            raise SkitError(f"{label}에 줄바꿈 불가")
    url = single_line(args.url, "url")
    if not re.match(r"^https?://\S+$", url):
        raise SkitError(f"url은 http(s)여야 하며 공백이 없어야 함: {url!r}")

    kind = _enum(enums, "kind", args.kind)
    access = _enum(enums, "access", args.access)
    commercial = _enum(enums, "commercial_use", args.commercial_use)
    human_bio = _enum(enums, "human_or_bio_data", args.human_or_bio)
    pii = _enum(enums, "pii_risk", args.pii_risk)
    probed = _enum(enums, "probed", args.probed)
    verdict = _enum(enums, "verdict", args.verdict)
    evidence = _enum(enums, "evidence", args.evidence)
    license_ = single_line(args.license, "license")
    if not license_:
        raise SkitError("license는 비울 수 없음 (모르면 'UNKNOWN'으로 적으세요)")

    n_records = ""
    if args.n_records not in (None, ""):
        if not str(args.n_records).isdigit():
            raise SkitError("n_records는 0 이상의 정수여야 함 (모르면 생략)")
        n_records = str(int(args.n_records))
    checked = parse_date(args.checked_on or today(), "checked_on")
    if checked > parse_date(today()):
        raise SkitError("checked_on이 미래 날짜임")

    # --- 정직성 규칙 ---
    if human_bio == "YES" and verdict == "FIT":
        raise SkitError("사람·생체 데이터는 FIT로 기록할 수 없음 — 사용자 지시 없이 수집 금지(AGENTS.md 9번). PARTIAL/UNFIT/UNKNOWN 사용")
    if pii == "HIGH" and verdict == "FIT":
        raise SkitError("개인정보 위험 HIGH는 FIT로 기록할 수 없음")
    if verdict == "FIT":
        missing = [k for k, v in (("access", access), ("license", license_.upper()),
                                  ("human_or_bio_data", human_bio)) if v == "UNKNOWN"]
        if missing:
            raise SkitError(f"FIT는 {', '.join(missing)}가 확인된 뒤에만 가능 (현재 UNKNOWN)")
        if evidence == "UNKNOWN":
            raise SkitError("FIT는 evidence가 VERIFIED 또는 REPORTED여야 함")
    if evidence == "VERIFIED" and probed == "NONE":
        raise SkitError("evidence=VERIFIED는 직접 조회(probed=META 또는 SAMPLE)했을 때만 가능. 문서만 읽었다면 REPORTED")

    _, md_ids, _, _ = load_sources(dest, profile)
    if args.source_id not in md_ids:
        raise SkitError(f"등록되지 않은 source_id: {args.source_id} — 먼저 source-add로 이 소스의 문서 페이지를 등록하세요.")

    path = registry_path(dest, profile)
    rows = read_registry(path)
    if args.ds_id:
        m = ID_RE.match(args.ds_id)
        if not m:
            raise SkitError(f"ds_id 형식 오류: {args.ds_id!r} (예: DS-001)")
        ds_id = args.ds_id
    else:
        same = next((r for r in rows if r["name"] == name and r["provider"] == provider), None)
        if same:
            ds_id = same["ds_id"]
        else:
            nums = [int(ID_RE.match(r["ds_id"]).group(1)) for r in rows if ID_RE.match(r["ds_id"])]
            ds_id = f"DS-{(max(nums) + 1) if nums else 1:03d}"
    values = [ds_id, name, provider, kind, url, args.source_id, single_line(args.topic, "topic"),
              single_line(args.modality, "modality"), access, license_, commercial, n_records,
              single_line(args.size_note, "size_note"), single_line(args.time_span, "time_span"),
              single_line(args.update_freq, "update_freq"), single_line(args.rate_limit, "rate_limit"),
              human_bio, pii, probed, verdict, evidence, checked.isoformat(), single_line(args.notes, "notes")]
    same_day = [r for r in rows if r["ds_id"] == ds_id and r["checked_on"] == checked.isoformat()]
    if any(list(r.values()) == values for r in same_day):
        raise SkitError(f"{ds_id}의 {checked} 스냅샷과 내용이 완전히 같은 행이 이미 있음")
    text, bom, eol = read_text_meta(path)
    buf = io.StringIO()
    csv.writer(buf, lineterminator=eol).writerow(values)
    new_text = text + ("" if text.endswith(eol) or not text else eol) + buf.getvalue()

    print(f"{'[dry-run] ' if args.dry_run else ''}데이터 소스 스냅샷 추가: {ds_id} {name} ({kind}) "
          f"접근 {access} / 라이선스 {license_} / n={n_records or '미상'} / probed {probed} / "
          f"verdict {verdict} ({evidence}) / 확인 {checked}")
    if same_day:
        print(f"  ! 같은 날짜({checked})의 이전 스냅샷이 있어 이 행이 최신본으로 대체합니다(이전 행은 이력으로 보존).")
    if human_bio == "YES":
        print("  ! 사람·생체 데이터: 수집하지 말고 메타데이터만 기록합니다(AGENTS.md 9번).")
    if access == "PAID":
        print("  ! 유료 접근: 비용은 `pricing-add`로 가격 스냅샷을 기록하고 사용 전에 승인을 받으세요.")
    if not args.dry_run:
        write_text_meta(path, new_text, bom)
    return 0


def cmd_datasource_summary(args):
    dest, _, profile = load_data_profile(args.dest, args.profile)
    rows = read_registry(registry_path(dest, profile))
    stale_days = ((profile.get("recheck_days") or {}).get("datasources", 90))
    today_d = parse_date(today())
    latest = latest_snapshots(rows)
    items = []
    for r in latest.values():
        topics = [t.strip() for t in re.split(r"[;,]", r["topic"]) if t.strip()]
        if args.topic and args.topic not in topics:
            continue
        items.append(r)
    items.sort(key=lambda r: r["ds_id"])

    label = f"주제 {args.topic}" if args.topic else "전체"
    if not items:
        print(f"데이터 소스 요약 ({label}): 등록된 소스 0건 — 이 주제는 아직 조사되지 않았거나 레지스트리에 없음")
        return 0

    def count(key):
        out = {}
        for r in items:
            out[r[key]] = out.get(r[key], 0) + 1
        return ", ".join(f"{k} {v}" for k, v in sorted(out.items()))

    fit = [r for r in items if r["verdict"] == "FIT"]
    print(f"데이터 소스 요약 ({label}) — 고유 소스 {len(items)}건 (스냅샷 {len(rows)}행 중 최신본 기준)")
    print(f"  적합도: {count('verdict')}")
    print(f"  접근: {count('access')} / 종류: {count('kind')}")
    print(f"  사람·생체 데이터: {count('human_or_bio_data')} / 근거 상태: {count('evidence')}")
    print(f"  유의미하게 사용 가능(FIT): {len(fit)}건 — FIT이면서 사람·생체 데이터가 아니고 개인정보 위험이 HIGH가 아님")
    if args.need_n is not None:
        print(f"  필요 표본 수 N={args.need_n:,} (입력된 가정값, 근거는 실험 설계 문서에서 확인)")
    print()
    for r in items:
        age = (today_d - datetime.date.fromisoformat(r["checked_on"])).days
        flags = []
        if age > stale_days:
            flags.append(f"재확인 필요({age}일 전, 기준 {stale_days}일)")
        if r["human_or_bio_data"] == "YES":
            flags.append("사람·생체")
        if args.need_n is not None:
            if r["n_records"]:
                flags.append("n 충분" if int(r["n_records"]) >= args.need_n else "n 부족")
            else:
                flags.append("n 미상")
        n_text = f"{int(r['n_records']):,}" if r["n_records"] else "미상"
        print(f"  {r['ds_id']} {r['name']} [{r['kind']}/{r['access']}] 라이선스 {r['license']}, 상업 {r['commercial_use']}, "
              f"n={n_text}, probed {r['probed']}, {r['verdict']}({r['evidence']}), 확인 {r['checked_on']}"
              + (f"  ← {'; '.join(flags)}" if flags else ""))
    print("\n주의: 소스 수가 많다고 유의미한 것은 아니다. n은 소스 간 중복될 수 있어 합산하지 않으며, "
          "FIT·n 충족은 필요 데이터 정의(지표·라벨·분할)를 만족하는지를 적합성 문서(FIT-###)에서 따로 확인해야 한다.")
    return 0
