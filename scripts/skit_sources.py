"""출처 등록: SOURCES.md / references.csv / references.bib 을 같은 ID로 동기화한다."""
import csv
import io
import re

from skit_common import (SkitError, load_data_profile, parse_date, require_profile_section, safe_join,
                         single_line, today)

CSV_FIELDS = ["id", "title", "source_type", "date", "url", "summary", "last_checked",
              "availability_or_validation"]
ROW_ID_RE = re.compile(r"^\|\s*(S-\d+)\s*\|")
DEFAULT_VALIDATION = "Published/reference only; no independent replication claimed"
BIBKEY_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_:.-]*$")


def read_text_meta(path):
    """(text, has_bom, eol) — 원본 BOM과 줄바꿈을 보존하기 위한 정보."""
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig")
    return text, raw.startswith(b"\xef\xbb\xbf"), ("\r\n" if "\r\n" in text else "\n")


def write_text_meta(path, text, bom):
    path.write_bytes((("﻿" if bom else "") + text).encode("utf-8"))


def md_source_ids(md_text):
    return {m.group(1) for line in md_text.splitlines() if (m := ROW_ID_RE.match(line))}


def read_csv_rows(text):
    reader = csv.DictReader(io.StringIO(text))
    return reader.fieldnames, list(reader)


def source_paths(dest, profile):
    section = require_profile_section(profile, "sources")
    paths = {k: safe_join(dest, section[k]) for k in ("index", "csv", "bib") if k in section}
    for k in ("index", "csv", "bib"):
        if k not in paths:
            raise SkitError(f"프로필 sources 설정에 '{k}' 없음")
        if not paths[k].is_file():
            raise SkitError(f"출처 파일 없음: {paths[k]} (scaffold 또는 경로 확인)")
    return paths


def load_sources(dest, profile):
    """등록된 출처를 읽고 SOURCES.md와 CSV의 ID가 일치하는지 확인한다."""
    paths = source_paths(dest, profile)
    md_text, _, _ = read_text_meta(paths["index"])
    csv_text, _, _ = read_text_meta(paths["csv"])
    fields, rows = read_csv_rows(csv_text)
    md_ids, csv_ids = md_source_ids(md_text), {r["id"] for r in rows}
    if md_ids != csv_ids:
        only_md, only_csv = sorted(md_ids - csv_ids), sorted(csv_ids - md_ids)
        raise SkitError("SOURCES.md와 references.csv의 ID가 다름 — 먼저 맞추세요. "
                        f"SOURCES.md에만: {only_md or '-'}, CSV에만: {only_csv or '-'}")
    return paths, md_ids, fields, rows


def _norm_url(u):
    return u.strip().rstrip("/").lower()


def _md_cell(text):
    return text.replace("|", "\\|")


def _bib_escape(text):
    return re.sub(r"([&%$#_])", r"\\\1", text)


def cmd_source_add(args):
    dest, _, profile = load_data_profile(args.dest, args.profile)
    types = profile.get("source_types") or []
    if args.type not in types:
        raise SkitError(f"출처 유형 오류: {args.type!r}. 가능: {', '.join(types)}")
    title = single_line(args.title, "title")
    purpose = single_line(args.purpose, "purpose")
    date = single_line(args.date, "date")
    url = single_line(args.url, "url")
    if not title or not purpose or not date:
        raise SkitError("title, purpose, date는 비울 수 없음")
    if not re.match(r"^https?://\S+$", url):
        raise SkitError(f"url은 http(s)여야 하며 공백이 없어야 함: {url!r}")
    checked = args.checked or today()
    parse_date(checked, "checked")
    summary = single_line(args.summary, "summary") or purpose
    validation = single_line(args.validation, "validation") or DEFAULT_VALIDATION

    paths, md_ids, _, rows = load_sources(dest, profile)
    for r in rows:
        if _norm_url(r["url"]) == _norm_url(url):
            raise SkitError(f"이미 등록된 URL: {r['id']} ({r['title']}) — 재확인이면 source-touch를 쓰세요.")
    nums = [int(i[2:]) for i in md_ids]
    n = (max(nums) + 1) if nums else 1
    sid = f"S-{n:03d}"

    # SOURCES.md: 표의 마지막 행 뒤에 삽입 (표 뒤의 설명 bullet을 건드리지 않음)
    md_text, md_bom, md_eol = read_text_meta(paths["index"])
    lines = md_text.split(md_eol)
    last = max((i for i, ln in enumerate(lines) if ROW_ID_RE.match(ln)), default=None)
    if last is None:
        raise SkitError("SOURCES.md에서 출처 표(| S-###) 행을 찾지 못함")
    link_title = title.replace("[", "(").replace("]", ")")
    url_md = url.replace(" ", "%20").replace("(", "%28").replace(")", "%29")
    row_md = f"| {sid} | [{_md_cell(link_title)}]({url_md}) | {args.type} | {_md_cell(date)} | {_md_cell(purpose)} |"
    lines.insert(last + 1, row_md)
    md_new = md_eol.join(lines)

    # CSV
    csv_text, csv_bom, csv_eol = read_text_meta(paths["csv"])
    buf = io.StringIO()
    csv.writer(buf, lineterminator=csv_eol).writerow(
        [sid, title, args.type, date, url, summary, checked, validation])
    csv_new = csv_text + ("" if csv_text.endswith(csv_eol) or not csv_text else csv_eol) + buf.getvalue()

    # BibTeX (@misc 최소 항목, note에 S-ID 기록)
    bib_text, bib_bom, _ = read_text_meta(paths["bib"])
    key = args.bibkey or f"s{n:03d}"
    if not BIBKEY_RE.match(key):
        raise SkitError(f"bibkey 형식 오류: {key!r}")
    if re.search(rf"@\w+\s*\{{\s*{re.escape(key)}\s*,", bib_text):
        raise SkitError(f"이미 있는 bibkey: {key}")
    year = date[:4] if re.match(r"^\d{4}", date) else None
    entry = [f"@misc{{{key},", f"  title={{{_bib_escape(title)}}},",
             f"  howpublished={{\\url{{{url}}}}},"]
    if year:
        entry.append(f"  year={{{year}}},")
    entry.append(f"  note={{{sid}; accessed {checked}}}")
    entry.append("}")
    bib_new = bib_text + ("" if bib_text.endswith("\n") or not bib_text else "\n") + "\n".join(entry) + "\n"

    print(f"{'[dry-run] ' if args.dry_run else ''}출처 {sid} 등록: {title}")
    print(f"  SOURCES.md: {row_md}")
    print(f"  references.csv: {sid},{args.type},{date},{url},… last_checked={checked}")
    print(f"  references.bib: @misc{{{key}}}")
    if args.dry_run:
        return 0
    write_text_meta(paths["index"], md_new, md_bom)
    write_text_meta(paths["csv"], csv_new, csv_bom)
    write_text_meta(paths["bib"], bib_new, bib_bom)
    print("알림: 출처 유형이 PEER_REVIEWED가 아니면 SOURCES.md 하단 주의 문구가 필요한지 확인하세요.")
    return 0


def cmd_source_touch(args):
    dest, _, profile = load_data_profile(args.dest, args.profile)
    date = args.date or today()
    parse_date(date, "date")
    paths, _, fields, rows = load_sources(dest, profile)
    wanted = set(args.ids)
    known = {r["id"] for r in rows}
    if wanted - known:
        raise SkitError(f"등록되지 않은 ID: {', '.join(sorted(wanted - known))}")
    if args.note and args.append_note:
        raise SkitError("--note와 --append-note는 함께 쓸 수 없음")
    note = single_line(args.note, "note") if args.note else None
    append = single_line(args.append_note, "append-note") if args.append_note else None
    for r in rows:
        if r["id"] in wanted:
            r["last_checked"] = date
            if note:
                r["availability_or_validation"] = note
            elif append:  # 기존 문구는 보존하고 뒤에 덧붙인다
                old = (r.get("availability_or_validation") or "").strip()
                r["availability_or_validation"] = f"{old}; {append}" if old else append
    _, bom, eol = read_text_meta(paths["csv"])
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, lineterminator=eol)
    w.writeheader()
    w.writerows(rows)
    if args.dry_run:
        print(f"[dry-run] {', '.join(sorted(wanted))} last_checked → {date}")
        return 0
    write_text_meta(paths["csv"], buf.getvalue(), bom)
    print(f"{', '.join(sorted(wanted))} last_checked → {date}")
    return 0
