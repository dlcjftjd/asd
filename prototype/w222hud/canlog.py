"""수동 관측(listen-only)으로 받은 CAN 로그를 오프라인으로 분석한다.

목적: 순정 COMAND가 길안내를 할 때만 나타나거나 내용이 바뀌는 메시지 후보를 좁힌다.
송신 기능은 없다. 입력은 파일뿐이다.

지원 형식
  candump -L :  (1700000000.123456) can0 1A4#0011223344556677
  candump 기본:   can0  1A4   [8]  00 11 22 33 44 55 66 77
  둘 다 확장 ID(8자리 16진)도 읽는다.

사용 예 (차량에서 순정 내비 '안내 없음' 구간과 '안내 중' 구간을 따로 기록한 뒤)
  python -m w222hud.canlog baseline.log guidance.log
"""

from __future__ import annotations

import argparse
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from statistics import median
from typing import Iterable, Iterator

_L = re.compile(r"^\((?P<t>[\d.]+)\)\s+(?P<if>\S+)\s+(?P<id>[0-9A-Fa-f]{3,8})#(?P<data>[0-9A-Fa-f]*)")
_D = re.compile(r"^\s*(?:\((?P<t>[\d.]+)\)\s+)?(?P<if>\S+)\s+(?P<id>[0-9A-Fa-f]{3,8})\s+\[(?P<dlc>\d+)\]\s*(?P<data>(?:[0-9A-Fa-f]{2}\s*)*)")


@dataclass(frozen=True)
class Rec:
    t: float
    iface: str
    can_id: int
    data: bytes


def parse_lines(lines: Iterable[str]) -> Iterator[Rec]:
    n = 0
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = _L.match(line) or _D.match(line)
        if not m:
            continue
        t = float(m.group("t")) if m.group("t") else float(n) * 0.001
        data = bytes.fromhex(m.group("data").replace(" ", ""))
        n += 1
        yield Rec(t=t, iface=m.group("if"), can_id=int(m.group("id"), 16), data=data)


def load(path: Path) -> list[Rec]:
    with open(path, encoding="utf-8", errors="replace") as fh:
        return list(parse_lines(fh))


@dataclass
class IdStats:
    can_id: int
    count: int
    period_ms: float | None
    distinct_payloads: int
    changing_bytes: tuple[int, ...]


def stats(recs: list[Rec]) -> dict[int, IdStats]:
    by: dict[int, list[Rec]] = defaultdict(list)
    for r in recs:
        by[r.can_id].append(r)
    out = {}
    for cid, rs in by.items():
        ts = [r.t for r in rs]
        gaps = [b - a for a, b in zip(ts, ts[1:]) if b > a]
        maxlen = max(len(r.data) for r in rs)
        changing = tuple(
            i for i in range(maxlen) if len({r.data[i] for r in rs if len(r.data) > i}) > 1
        )
        out[cid] = IdStats(
            can_id=cid,
            count=len(rs),
            period_ms=median(gaps) * 1000 if gaps else None,
            distinct_payloads=len({r.data for r in rs}),
            changing_bytes=changing,
        )
    return out


@dataclass
class Candidate:
    can_id: int
    score: float
    why: str


def compare(baseline: list[Rec], target: list[Rec]) -> list[Candidate]:
    """baseline(순정 안내 없음) 대비 target(순정 안내 중)에서 달라진 ID를 점수순으로."""
    b, t = stats(baseline), stats(target)
    dur_b = (baseline[-1].t - baseline[0].t) if len(baseline) > 1 else 1.0
    dur_t = (target[-1].t - target[0].t) if len(target) > 1 else 1.0
    out: list[Candidate] = []
    for cid, ts in t.items():
        if cid not in b:
            out.append(Candidate(cid, 100.0 + ts.count / dur_t, "안내 중에만 나타남"))
            continue
        bs = b[cid]
        rate_b, rate_t = bs.count / dur_b, ts.count / dur_t
        new_bytes = sorted(set(ts.changing_bytes) - set(bs.changing_bytes))
        score = 0.0
        why = []
        if new_bytes:
            score += 10 * len(new_bytes)
            why.append(f"새로 바뀌는 바이트 {new_bytes}")
        if ts.distinct_payloads > 2 * max(1, bs.distinct_payloads):
            score += 5
            why.append(f"페이로드 종류 {bs.distinct_payloads}→{ts.distinct_payloads}")
        if rate_b > 0 and rate_t / rate_b > 1.5:
            score += 3
            why.append(f"빈도 {rate_b:.1f}→{rate_t:.1f}/s")
        if score:
            out.append(Candidate(cid, score, ", ".join(why)))
    for cid in b.keys() - t.keys():
        out.append(Candidate(cid, 50.0, "안내 중에는 사라짐"))
    return sorted(out, key=lambda c: -c.score)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="순정 내비 안내 on/off 로그 비교 (오프라인, 송신 없음)")
    ap.add_argument("baseline", type=Path)
    ap.add_argument("target", type=Path)
    ap.add_argument("--top", type=int, default=20)
    a = ap.parse_args(argv)
    cands = compare(load(a.baseline), load(a.target))
    print(f"{'ID':>10}  {'점수':>6}  근거")
    for c in cands[: a.top]:
        cid = f"0x{c.can_id:03X}" if c.can_id < 0x800 else f"0x{c.can_id:08X}"
        print(f"{cid:>10}  {c.score:6.1f}  {c.why}")
    if not cands:
        print("차이 없음")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
