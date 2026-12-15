"""skit 공통 도구: 프로필/설정 로딩, 경로 안전장치, 날짜, frontmatter."""
import datetime
import json
import os
import re
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
CONFIG_NAME = ".structure.json"
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


class SkitError(Exception):
    pass


# ---------- 프로필 탐색 ----------

def profile_roots():
    roots = []
    env = os.environ.get("SKIT_PROFILES_DIR")
    if env:
        roots.append(Path(env).expanduser())
    roots.append(Path.home() / ".claude" / "structure-profiles")
    roots.append(PLUGIN_ROOT / "profiles")
    return roots


def find_profile_dir(name):
    if not NAME_RE.match(name):
        raise SkitError(f"잘못된 프로필 이름: {name!r}")
    for root in profile_roots():
        if (root / name / "profile.json").is_file():
            return root / name
    raise SkitError(f"프로필을 찾을 수 없음: {name} (탐색: {', '.join(str(r) for r in profile_roots())})")


def load_config(dest):
    path = dest / CONFIG_NAME
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise SkitError(f"{CONFIG_NAME} 파싱 실패: {e}")


def load_profile(name, cfg):
    """프로필을 읽고 프로젝트 설정(.structure.json)의 paths/templates_dir 덮어쓰기를 적용한다."""
    pdir = find_profile_dir(name)
    profile = json.loads((pdir / "profile.json").read_text(encoding="utf-8"))
    profile["_dir"] = pdir
    profile.setdefault("dirs", [])
    profile.setdefault("required_files", [])
    profile.setdefault("doc_types", {})
    for dtype, path in (cfg.get("paths") or {}).items():
        if dtype not in profile["doc_types"]:
            raise SkitError(f"{CONFIG_NAME}의 paths에 알 수 없는 문서 유형: {dtype}")
        profile["doc_types"][dtype]["path"] = path
    if cfg.get("templates_dir"):
        profile["templates_dir"] = cfg["templates_dir"]
    return profile


def resolve_profile_name(dest, cfg, override):
    name = override or cfg.get("profile")
    if not name:
        raise SkitError(f"프로필을 알 수 없음: {CONFIG_NAME}가 없으면 --profile을 지정하세요.")
    return name


def resolve_vault(dest, cfg):
    """설정의 vault 경로(없으면 환경변수 SKIT_VAULT). 없으면 None."""
    raw = cfg.get("vault") or os.environ.get("SKIT_VAULT")
    if not raw:
        return None
    p = Path(raw).expanduser()
    if not p.is_absolute():
        p = (dest / p)
    return p.resolve()


def resolve_data_root(dest_arg, profile_override=None):
    """출처·가격처럼 vault에 사는 데이터의 루트를 정한다.
    --dest가 명시되면 그곳, 아니면 현재 폴더의 .structure.json에 적힌 vault, 없으면 현재 폴더."""
    if dest_arg:
        dest = Path(dest_arg).expanduser().resolve()
        return dest, load_config(dest)
    cwd = Path.cwd().resolve()
    cfg = load_config(cwd)
    vault = resolve_vault(cwd, cfg)
    if vault:
        if not vault.is_dir():
            raise SkitError(f"설정된 vault 경로가 폴더가 아님: {vault}")
        return vault, load_config(vault)
    return cwd, cfg


def load_data_profile(dest_arg, profile_override=None):
    dest, cfg = resolve_data_root(dest_arg)
    profile = load_profile(resolve_profile_name(dest, cfg, profile_override), cfg)
    return dest, cfg, profile


# ---------- 경로·날짜·문자열 ----------

def safe_join(base, rel):
    """rel이 base 밖으로 나가지 못하게 막는다 (프로필/설정이 외부 파일을 건드리지 못하도록)."""
    base_r = base.resolve()
    target = (base_r / rel).resolve()
    if target != base_r and base_r not in target.parents:
        raise SkitError(f"대상 폴더 밖으로 나가는 경로 거부: {rel}")
    return target


def today():
    """오늘 날짜. 테스트 재현을 위해 환경변수 SKIT_TODAY(YYYY-MM-DD)로 고정할 수 있다."""
    fixed = os.environ.get("SKIT_TODAY")
    if fixed:
        return datetime.date.fromisoformat(fixed).isoformat()
    return datetime.date.today().isoformat()


def parse_date(text, label="날짜"):
    try:
        return datetime.date.fromisoformat(text)
    except (TypeError, ValueError):
        raise SkitError(f"{label} 형식 오류(YYYY-MM-DD): {text!r}")


def split_frontmatter(text):
    m = re.match(r"---\n(.*?)\n---\n?", text, re.S)
    if not m:
        return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        v = v.strip()
        if v.startswith("[") and v.endswith("]"):
            v = [x.strip() for x in v[1:-1].split(",") if x.strip()]
        meta[k.strip()] = v
    return meta, text[m.end():]


def require_profile_section(profile, key):
    section = profile.get(key)
    if not section:
        raise SkitError(f"프로필 {profile['name']}에 '{key}' 설정이 없음")
    return section


def single_line(value, label):
    value = (value or "").strip()
    if "\n" in value or "\r" in value:
        raise SkitError(f"{label}에 줄바꿈을 쓸 수 없음")
    return value
