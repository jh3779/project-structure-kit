"""재확인 대상 탐지: 출처(변경 가능한 유형)와 가격 스냅샷의 확인일이 기준을 넘었는지 본다."""
import datetime

from skit_common import load_data_profile, parse_date, today
from skit_costs import pricing_path, read_pricing
from skit_datasources import latest_snapshots, read_registry, registry_path
from skit_sources import load_sources

DEFAULT_VOLATILE = ["OFFICIAL_DOC", "VENDOR_CLAIM", "OFFICIAL_NEWS", "REPOSITORY"]


def cmd_recheck_scan(args):
    dest, _, profile = load_data_profile(args.dest, args.profile)
    today_d = parse_date(today())
    days = profile.get("recheck_days") or {}
    src_days = args.days if args.days is not None else days.get("sources", 90)
    pr_days = args.pricing_days if args.pricing_days is not None else days.get("pricing", 30)
    volatile = set(profile.get("volatile_source_types") or DEFAULT_VOLATILE)

    stale, skipped = [], 0
    _, _, _, rows = load_sources(dest, profile)
    for r in rows:
        if r["source_type"] not in volatile:
            skipped += 1
            continue
        raw = (r.get("last_checked") or "").strip()
        try:
            age = (today_d - datetime.date.fromisoformat(raw)).days
        except ValueError:
            stale.append((10**6, f"{r['id']} {r['title']} — 확인일 없음 또는 형식 오류({raw!r})"))
            continue
        if age > src_days:
            stale.append((age, f"{r['id']} {r['title']} [{r['source_type']}] — 확인 {age}일 전 (기준 {src_days}일)"))

    pricing_count = 0
    if profile.get("costs"):
        prows = read_pricing(pricing_path(dest, profile))
        latest = {}
        for r in prows:
            key = (r["provider"], r["model_id"])
            if key not in latest or r["checked_on"] > latest[key]["checked_on"]:
                latest[key] = r
        pricing_count = len(latest)
        for (prov, model), r in latest.items():
            try:
                age = (today_d - datetime.date.fromisoformat(r["checked_on"])).days
            except ValueError:
                stale.append((10**6, f"PRICING {prov}:{model} — checked_on 형식 오류({r['checked_on']!r})"))
                continue
            if age > pr_days:
                stale.append((age, f"PRICING {prov}:{model} (출처 {r['source_id']}) — 확인 {age}일 전 (기준 {pr_days}일)"))

    ds_count = 0
    if profile.get("datasources"):
        ds_days = args.datasource_days if args.datasource_days is not None else days.get("datasources", 90)
        ds_latest = latest_snapshots(read_registry(registry_path(dest, profile)))
        ds_count = len(ds_latest)
        for ds_id, r in ds_latest.items():
            try:
                age = (today_d - datetime.date.fromisoformat(r["checked_on"])).days
            except ValueError:
                stale.append((10**6, f"DATASOURCE {ds_id} {r['name']} — checked_on 형식 오류({r['checked_on']!r})"))
                continue
            if age > ds_days:
                stale.append((age, f"DATASOURCE {ds_id} {r['name']} [{r['kind']}] — 확인 {age}일 전 (기준 {ds_days}일)"))

    stale.sort(key=lambda t: -t[0])
    print(f"재확인 점검 ({today_d}): 출처 {len(rows) - skipped}건(변경 가능 유형) + 가격 모델 {pricing_count}건 + "
          f"데이터 소스 {ds_count}건 검사, 대상 {len(stale)}건 — 논문류 {skipped}건은 대상 아님")
    for _, msg in stale:
        print(f"  [recheck-needed] {msg}")
    return 1 if (stale and args.strict) else 0
