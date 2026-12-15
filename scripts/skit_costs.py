"""API 가격 스냅샷(PRICING.csv)과 비용 계산. 가격은 행 추가만 하고 덮어쓰지 않는다."""
import csv
import io
import re
from decimal import Decimal, InvalidOperation

from skit_common import (SkitError, load_data_profile, parse_date, require_profile_section, safe_join,
                         single_line, today)
from skit_sources import load_sources, read_text_meta, write_text_meta

PRICING_FIELDS = ["provider", "model_id", "input_per_mtok", "output_per_mtok", "cached_input_per_mtok",
                  "batch_discount_pct", "currency", "context_window", "source_id", "effective_date",
                  "checked_on", "notes"]
MTOK = Decimal(1_000_000)


def pricing_path(dest, profile):
    section = require_profile_section(profile, "costs")
    return safe_join(dest, section["pricing_csv"])


def read_pricing(path):
    if not path.is_file():
        raise SkitError(f"가격 파일 없음: {path}")
    text, _, _ = read_text_meta(path)
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != PRICING_FIELDS:
        raise SkitError(f"PRICING.csv 헤더가 예상과 다름: {reader.fieldnames}")
    return list(reader)


def _dec(value, label, allow_empty=False):
    value = (value or "").strip()
    if not value:
        if allow_empty:
            return None
        raise SkitError(f"{label}은 비울 수 없음")
    try:
        d = Decimal(value)
    except InvalidOperation:
        raise SkitError(f"{label}은 숫자여야 함: {value!r}")
    if not d.is_finite() or d < 0:
        raise SkitError(f"{label}은 0 이상의 유한한 수여야 함: {value!r}")
    return d


def _fmt(d, places=6):
    return format(d.quantize(Decimal(1).scaleb(-places)), "f")


def cmd_pricing_add(args):
    dest, _, profile = load_data_profile(args.dest, args.profile)
    provider = single_line(args.provider, "provider")
    model = single_line(args.model, "model")
    if not provider or not model or "," in provider + model:
        raise SkitError("provider/model은 비울 수 없고 쉼표를 쓸 수 없음")
    inp = _dec(args.input_per_mtok, "input_per_mtok")
    out = _dec(args.output_per_mtok, "output_per_mtok")
    cached = _dec(args.cached_input_per_mtok, "cached_input_per_mtok", allow_empty=True)
    batch = _dec(args.batch_discount_pct, "batch_discount_pct", allow_empty=True)
    if batch is not None and batch > 100:
        raise SkitError("batch_discount_pct는 100 이하여야 함")
    currency = (args.currency or "USD").strip().upper()
    if not re.match(r"^[A-Z]{3}$", currency):
        raise SkitError(f"currency는 3글자 코드여야 함: {currency!r}")
    ctx = (args.context_window or "").strip()
    if ctx and not ctx.isdigit():
        raise SkitError("context_window는 정수(토큰 수)여야 함")
    eff = parse_date(args.effective_date, "effective_date")
    checked = parse_date(args.checked_on or today(), "checked_on")
    if checked < eff:
        raise SkitError("checked_on이 effective_date보다 앞설 수 없음")
    if checked > parse_date(today()):
        raise SkitError("checked_on이 미래 날짜임")
    notes = single_line(args.notes, "notes")

    _, md_ids, _, _ = load_sources(dest, profile)
    if args.source_id not in md_ids:
        raise SkitError(f"등록되지 않은 source_id: {args.source_id} — 먼저 source-add로 출처를 등록하세요.")

    path = pricing_path(dest, profile)
    rows = read_pricing(path)
    for r in rows:
        if (r["provider"], r["model_id"], r["effective_date"]) == (provider, model, eff.isoformat()):
            raise SkitError("같은 (provider, model, effective_date) 스냅샷이 이미 있음 — 행을 고치지 말고 "
                            "가격이 바뀐 새 적용일로 추가하세요.")
    prev = max((r for r in rows if r["provider"] == provider and r["model_id"] == model
                and r["effective_date"] < eff.isoformat()), key=lambda r: r["effective_date"], default=None)

    text, bom, eol = read_text_meta(path)
    buf = io.StringIO()
    csv.writer(buf, lineterminator=eol).writerow([
        provider, model, str(inp), str(out), "" if cached is None else str(cached),
        "" if batch is None else str(batch), currency, ctx, args.source_id, eff.isoformat(),
        checked.isoformat(), notes])
    new_text = text + ("" if text.endswith(eol) or not text else eol) + buf.getvalue()

    print(f"{'[dry-run] ' if args.dry_run else ''}가격 스냅샷 추가: {provider}:{model} "
          f"입력 {inp} / 출력 {out} {currency} per MTok (적용 {eff}, 확인 {checked}, 출처 {args.source_id})")
    if prev:
        same = (prev["input_per_mtok"], prev["output_per_mtok"]) == (str(inp), str(out))
        print(f"  직전 스냅샷({prev['effective_date']}) 대비: "
              + ("입력·출력 단가 동일" if same else f"입력 {prev['input_per_mtok']}→{inp}, 출력 {prev['output_per_mtok']}→{out}"))
    if not args.dry_run:
        write_text_meta(path, new_text, bom)
    return 0


def pick_snapshot(rows, provider, model, as_of):
    cand = [r for r in rows if r["provider"] == provider and r["model_id"] == model
            and r["effective_date"] <= as_of.isoformat()]
    if not cand:
        raise SkitError(f"{provider}:{model}의 {as_of} 이전 스냅샷이 없음")
    return max(cand, key=lambda r: (r["effective_date"], r["checked_on"]))


def cmd_cost_calc(args):
    dest, _, profile = load_data_profile(args.dest, args.profile)
    rows = read_pricing(pricing_path(dest, profile))
    pricing_days = (profile.get("recheck_days") or {}).get("pricing", 30)
    today_d = parse_date(today())
    as_of = parse_date(args.as_of, "as-of") if args.as_of else today_d

    for label, val in (("in-tokens", args.in_tokens), ("cached-in-tokens", args.cached_in_tokens),
                       ("out-tokens", args.out_tokens)):
        if val < 0:
            raise SkitError(f"{label}은 0 이상이어야 함")
    if args.requests < 1:
        raise SkitError("requests는 1 이상이어야 함")
    success = None
    if args.success_rate is not None:
        success = _dec(args.success_rate, "success-rate")
        if not (0 < success <= 1):
            raise SkitError("success-rate는 0 초과 1 이하여야 함")

    results, currencies = [], set()
    for spec in args.model:
        if ":" not in spec:
            raise SkitError(f"--model은 provider:model 형식이어야 함: {spec!r}")
        provider, model = spec.split(":", 1)
        snap = pick_snapshot(rows, provider, model, as_of)
        inp, out = Decimal(snap["input_per_mtok"]), Decimal(snap["output_per_mtok"])
        cached_p = Decimal(snap["cached_input_per_mtok"]) if snap["cached_input_per_mtok"] else None
        warns = []
        if args.cached_in_tokens and cached_p is None:
            warns.append("캐시 입력 단가가 없어 일반 입력 단가로 계산함")
        cached_unit = cached_p if cached_p is not None else inp
        c_in = Decimal(args.in_tokens) / MTOK * inp
        c_cached = Decimal(args.cached_in_tokens) / MTOK * cached_unit
        c_out = Decimal(args.out_tokens) / MTOK * out
        per_req = c_in + c_cached + c_out
        total = per_req * args.requests
        per_success = (total / (Decimal(args.requests) * success)) if success else None
        age = (today_d - parse_date(snap["checked_on"])).days
        if age > pricing_days:
            warns.append(f"가격 확인일이 {age}일 전 (기준 {pricing_days}일) — 재확인 필요 `recheck-needed`")
        currencies.add(snap["currency"])
        results.append((spec, snap, inp, out, cached_unit, c_in, c_cached, c_out, per_req, total, per_success, warns))

    print(f"입력: 캐시 미적중 {args.in_tokens:,} / 캐시 적중 {args.cached_in_tokens:,} / 출력 {args.out_tokens:,} tok × 요청 {args.requests:,}"
          + (f", 성공률 가정 {success}" if success else ""))
    for spec, snap, inp, out, cu, c_in, c_cached, c_out, per_req, total, per_success, warns in results:
        cur = snap["currency"]
        print(f"\n[{spec}] 스냅샷 적용 {snap['effective_date']} / 확인 {snap['checked_on']} / 출처 {snap['source_id']}")
        print(f"  입력   {args.in_tokens:,} ÷ 1,000,000 × {inp} = {_fmt(c_in)} {cur}")
        print(f"  캐시   {args.cached_in_tokens:,} ÷ 1,000,000 × {cu} = {_fmt(c_cached)} {cur}")
        print(f"  출력   {args.out_tokens:,} ÷ 1,000,000 × {out} = {_fmt(c_out)} {cur}")
        print(f"  요청당 {_fmt(per_req)} {cur}  →  합계({args.requests:,}건) {_fmt(total)} {cur}")
        if per_success is not None:
            print(f"  성공 1건당 {_fmt(per_success)} {cur}  (성공률 {success}는 입력한 가정값)")
        for w in warns:
            print(f"  ! {w}")
    if len(currencies) > 1:
        print(f"\n! 통화가 섞여 있음({', '.join(sorted(currencies))}) — 합산·직접 비교하지 마세요.")
    print("\n주의: 단가 기반 계산입니다. 같은 과제에서 품질을 측정하지 않았다면 효율 비교가 아니며 `HYPOTHESIS`로 취급하세요.")
    return 0
