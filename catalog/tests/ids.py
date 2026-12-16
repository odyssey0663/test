"""기능 · 테스트 고유 ID 검사의 공통 로직 (CLAUDE.md 「이름 규칙」의 고유 ID).

`notes/FEATURE_MAP.md`의 표와 테스트 파일이 서로 맞는지 본다. 검사 테스트는 `catalog/tests/test_2_ids.py` ·
`reservations/tests/test_3_ids.py`이고, 이 파일은 그 둘이 함께 쓰는 부품이다(테스트가 아니다).

잡는 것
    형식       기능 ID `F-{DOMAIN}-{NNN}` · 테스트 ID `T-{DOMAIN}-{NNN}-{TYPE}-{NNN}`(DOMAIN · TYPE 은 정해진 값)
    중복       같은 기능 ID · 테스트 ID · 테스트 함수 이름이 표에 두 번 나옴
    어긋남     표의 테스트 ID가 기능 ID와 다른 번호(`T-…-004-…`는 `F-…-004` 행에만 있어야 한다)
    연결       표가 가리키는 테스트 함수가 테스트 파일에 없음 / 테스트 위 주석의 ID가 표와 다름
테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 건너뛴다. 주석에 ID가 없는 옛 테스트(문제 1)는 표를 기준으로만 본다.
"""

import ast
import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
FEATURE_MAP = APP / "notes" / "FEATURE_MAP.md"

DOMAINS = ("CATALOG", "PRICING", "PICKUP", "COMMON")
TYPES = ("FUNC", "REG", "INT", "PERF")
FEATURE_ID = re.compile(r"F-([A-Z]+)-(\d{3})")
TEST_ID = re.compile(r"T-([A-Z]+)-(\d{3})-([A-Z]+)-(\d{3})")
TEST_REF = re.compile(r"(T-[A-Z]+-\d{3}-[A-Z]+-\d{3})\s*→\s*(test_\w+)")
ANY_FEATURE = re.compile(r"F-[A-Z]+-\d+")
ANY_TEST = re.compile(r"T-[A-Z]+-\d+-[A-Z]+-\d+")
EMPTY = ("", "—", "-", "(없음)")


def load_rows(path=FEATURE_MAP):
    """매핑 표의 행 목록 — {"fid", "feature", "code", "tests": [(테스트 ID, 테스트 이름)], "tests_raw", "criteria"}.

    첫 칸이 `F-`로 시작하는 표 줄만 읽는다(머리 · 구분 줄과 설명 글은 건너뛴다).
    """
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 5 or not cells[0].startswith("F-"):
            continue
        parts = [part.strip() for part in cells[3].split("<br>")]
        rows.append({
            "fid": cells[0], "feature": cells[1], "code": cells[2], "tests_raw": parts, "criteria": cells[4],
            "tests": [m.groups() for part in parts for m in [TEST_REF.fullmatch(part)] if m],
        })
    return rows


def map_errors(rows):
    """표 자체의 형식 · 중복 · 번호 어긋남. 문제가 없으면 빈 목록."""
    errors, seen_features, seen_tests, seen_names = [], set(), set(), set()
    for row in rows:
        fid = row["fid"]
        match = FEATURE_ID.fullmatch(fid)
        if not match or match.group(1) not in DOMAINS:
            errors.append(f"기능 ID 형식이 맞지 않다: {fid} (F-{{{'|'.join(DOMAINS)}}}-NNN)")
            continue
        if fid in seen_features:
            errors.append(f"기능 ID가 두 번 나온다: {fid}")
        seen_features.add(fid)
        domain, number = match.groups()
        for part in row["tests_raw"]:
            if part in EMPTY:
                continue
            ref = TEST_REF.fullmatch(part)
            if not ref:
                errors.append(f"{fid}: 테스트 칸이 `T-… → test_…` 꼴이 아니다: {part[:60]}")
                continue
            tid, name = ref.groups()
            parts = TEST_ID.fullmatch(tid)
            if not parts or parts.group(1) not in DOMAINS or parts.group(3) not in TYPES:
                errors.append(f"{fid}: 테스트 ID 형식이 맞지 않다: {tid} (TYPE 은 {'|'.join(TYPES)})")
                continue
            if (parts.group(1), parts.group(2)) != (domain, number):
                errors.append(f"{fid}: 테스트 ID {tid}의 영역 · 번호가 기능 ID와 다르다")
            if tid in seen_tests:
                errors.append(f"테스트 ID가 두 번 나온다: {tid}")
            seen_tests.add(tid)
            if name in seen_names:
                errors.append(f"테스트 함수 이름이 두 번 나온다: {name}")
            seen_names.add(name)
    return errors


def test_functions(apps):
    """{테스트 함수 이름: (파일 경로, 바로 위 주석 글)} — 지정한 앱의 test_*.py(ID 검사 파일 제외)에서 읽는다."""
    found = {}
    for app in apps:
        for file in sorted((APP / app / "tests").glob("test_*.py")):
            if file.stem.endswith("_ids"):
                continue
            source = file.read_text(encoding="utf-8")
            lines = source.splitlines()
            for node in ast.walk(ast.parse(source)):
                if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                    above = lines[node.lineno - 2].strip() if node.lineno >= 2 else ""
                    found[node.name] = (f"{app}/tests/{file.name}", above if above.startswith("#") else "")
    return found


def link_errors(rows, domains, apps):
    """표와 테스트 파일의 연결. domains 영역의 행만 본다.

    (1) 표가 가리키는 테스트 함수가 apps 의 테스트 파일에 있는가
    (2) 그 앱의 테스트 위 주석에 ID가 있으면, 표의 같은 테스트 · 같은 기능을 가리키는가
    """
    errors = []
    functions = test_functions(apps)
    mapped = {name: (tid, row["fid"]) for row in rows for tid, name in row["tests"] if row["fid"].split("-")[1] in domains}

    for name, (tid, fid) in sorted(mapped.items()):
        if name not in functions:
            errors.append(f"{fid}: 표의 테스트 {name}({tid})가 {'·'.join(apps)} 테스트 파일에 없다")

    by_tid = {tid: (row["fid"], name) for row in rows for tid, name in row["tests"]}
    for name, (path, comment) in sorted(functions.items()):
        for tid in ANY_TEST.findall(comment):
            if tid not in by_tid:
                errors.append(f"{path}:{name} 주석의 {tid}가 매핑 표에 없다")
            elif by_tid[tid][1] != name:
                errors.append(f"{path}:{name} 주석의 {tid}는 표에서 {by_tid[tid][1]}를 가리킨다")
        for fid in ANY_FEATURE.findall(comment):
            row_fids = {row["fid"] for row in rows}
            if fid not in row_fids:
                errors.append(f"{path}:{name} 주석의 {fid}가 매핑 표에 없다")
            elif name in mapped and mapped[name][1] != fid:
                errors.append(f"{path}:{name} 주석의 {fid}는 표에서 {mapped[name][1]}의 테스트다")
    return errors
