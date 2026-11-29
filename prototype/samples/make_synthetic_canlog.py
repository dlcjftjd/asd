"""canlog 분석기 시험용 '가상' candump 로그를 만든다.

주의: 여기 나오는 ID(0x7A0~0x7A5)는 일부러 지어낸 값이다. W222의 실제 메시지가 아니며
실차 분석 결과로 오해하면 안 된다.

python3 samples/make_synthetic_canlog.py   (prototype 폴더에서)
"""

import random
from pathlib import Path

HERE = Path(__file__).parent


def frames(guidance: bool, seconds: float = 10.0, seed: int = 1):
    rnd = random.Random(seed)
    t = 1_700_000_000.0
    out = []
    step = 0.01
    n = int(seconds / step)
    for k in range(n):
        t += step
        if k % 2 == 0:  # 50 Hz, 카운터만 도는 메시지
            out.append((t, 0x7A0, bytes([k % 16, 0, 0, 0, 0, 0, 0, 0])))
        if k % 10 == 0:  # 10 Hz, 속도처럼 천천히 변함
            v = 40 + (k // 100)
            out.append((t, 0x7A1, bytes([0, v, 0, 0, 0, 0, 0, 0])))
        if k % 20 == 0:  # 5 Hz, 안내 상태 메시지: 안내 중에만 바이트 1~3이 바뀜
            if guidance:
                dist = max(0, 800 - k)
                out.append((t, 0x7A2, bytes([1, rnd.choice([3, 4, 7]), dist >> 8, dist & 0xFF, 0, 0, 0, 0])))
            else:
                out.append((t, 0x7A2, bytes([0, 0, 0, 0, 0, 0, 0, 0])))
        if guidance and k % 50 == 0:  # 2 Hz, 안내 중에만 나타나는 메시지 (도로명 조각처럼)
            out.append((t, 0x7A5, bytes([k // 50 % 4, 0xEA, 0xB0, 0x95, 0xEB, 0x82, 0xA8, 0])))
    return out


def write(path: Path, rows):
    with open(path, "w") as fh:
        fh.write("# SYNTHETIC LOG - not real W222 traffic\n")
        for t, cid, data in rows:
            fh.write(f"({t:.6f}) vcan0 {cid:03X}#{data.hex().upper()}\n")


if __name__ == "__main__":
    write(HERE / "synthetic_baseline.log", frames(False))
    write(HERE / "synthetic_guidance.log", frames(True))
    print("ok")
