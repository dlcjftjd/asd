import importlib.util
from pathlib import Path

from w222hud.canlog import compare, parse_lines

SAMPLES = Path(__file__).parent.parent / "samples"


def _gen():
    spec = importlib.util.spec_from_file_location("gen", SAMPLES / "make_synthetic_canlog.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_parse_both_formats():
    recs = list(parse_lines([
        "(1700000000.100000) can0 1A4#0011223344556677",
        "  can1  18DAF110   [3]  01 02 03",
        "garbage",
    ]))
    assert recs[0].can_id == 0x1A4 and recs[0].data == bytes.fromhex("0011223344556677")
    assert recs[1].can_id == 0x18DAF110 and recs[1].data == b"\x01\x02\x03"


def test_compare_finds_synthetic_guidance_messages():
    g = _gen()
    as_recs = lambda rows: list(parse_lines(f"({t:.6f}) vcan0 {c:03X}#{d.hex()}" for t, c, d in rows))
    cands = compare(as_recs(g.frames(False)), as_recs(g.frames(True)))
    top = [c.can_id for c in cands[:2]]
    assert top == [0x7A5, 0x7A2]
    assert all(c.can_id not in (0x7A0, 0x7A1) for c in cands)
