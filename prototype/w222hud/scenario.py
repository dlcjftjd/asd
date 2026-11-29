"""시나리오 재생기: 앱 안내 데이터 + 고장 상황을 시간 순서로 흘려 보며
HUD 결정·게이트웨이 상태·안전 불변식을 확인한다. 실차·CAN 장치 없이 돈다.

시나리오 파일(JSONL) 한 줄 형식
  {"t": 3.0, "source": "tmap_uisdk", "payload": {...}}   앱 안내 데이터
  {"t": 9.0, "event": "app_crash"}                          앱 멈춤 (데이터·하트비트 끊김)
  이벤트: app_crash, app_restart, link_loss, link_restore,
          oem_guidance_on, oem_guidance_off, gateway_fault

실행
  python -m w222hud.scenario scenarios/tmap_city.jsonl --mapping-verified --png out/
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, field
from pathlib import Path

from .adapters import PARSERS
from .gateway_sim import Frame, GatewaySim, GwState
from .navstate import NavState
from .policy import HudArbiter, Passthrough, ShowGuidance, VehicleContext
from .render import ascii_frame, contact_sheet, png_frame

# 가상 메시지 이름. 실제 W222 메시지가 아니다.
SIM_NAV_MSG = "SIM_COMAND_NAV_GUIDANCE"
SIM_OTHER_MSGS = ("SIM_ADAS_WARNING", "SIM_VEHICLE_SPEED", "SIM_DOOR_STATUS")

TICK_S = 0.1


@dataclass
class Report:
    timeline: list[str] = field(default_factory=list)
    snapshots: list[tuple[float, str, object, int | None]] = field(default_factory=list)
    gateway_log: list[tuple[float, str]] = field(default_factory=list)
    violations: list[str] = field(default_factory=list)
    injected_frames: int = 0
    forwarded_frames: int = 0


def load_scenario(path: Path) -> list[dict]:
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line and not line.startswith("//"):
                rows.append(json.loads(line))
    return sorted(rows, key=lambda r: r["t"])


def run(rows: list[dict], mapping_verified: bool = False, ttl_s: float = 2.0) -> Report:
    rep = Report()
    arb = HudArbiter(ttl_s=ttl_s)
    gw = GatewaySim(nav_msgs=frozenset({SIM_NAV_MSG}))
    gw.boot(0.0)
    app_alive, link_ok, oem_nav = True, True, False
    last_state: NavState | None = None
    last_key = None
    end_t = (rows[-1]["t"] if rows else 0.0) + 4.0
    i = 0
    steps = int(round(end_t / TICK_S)) + 1
    for step in range(steps):
        t = round(step * TICK_S, 3)
        while i < len(rows) and rows[i]["t"] <= t + 1e-9:
            r = rows[i]
            i += 1
            ev = r.get("event")
            if ev:
                rep.timeline.append(f"{r['t']:6.1f}s  이벤트: {ev}")
                if ev == "app_crash":
                    app_alive = False
                elif ev == "app_restart":
                    app_alive = True
                elif ev == "link_loss":
                    link_ok = False
                elif ev == "link_restore":
                    link_ok = True
                elif ev == "oem_guidance_on":
                    oem_nav = True
                elif ev == "oem_guidance_off":
                    oem_nav = False
                elif ev == "gateway_fault":
                    gw.fault(t, "MCU 감시 타이머")
                continue
            if app_alive:
                last_state = PARSERS[r["source"]](r["payload"], timestamp=r["t"])
                arb.update(last_state)

        # 안드로이드 → 게이트웨이 하트비트 (앱이 살아 있고 링크가 붙어 있을 때만)
        if app_alive and link_ok:
            gw.heartbeat(t)
        decision = arb.decide(t, VehicleContext(oem_guidance_active=oem_nav, mapping_verified=mapping_verified))
        if app_alive and link_ok:
            gw.command(decision, t)

        # 가상 버스 프레임을 한 바퀴 흘린다
        for msg in (SIM_NAV_MSG,) + SIM_OTHER_MSGS:
            original = Frame(msg=msg, data=f"orig:{msg}:{step}".encode(), t=t)
            out = gw.forward(original)
            rep.forwarded_frames += 1
            if out is not original:
                rep.injected_frames += 1
                if msg != SIM_NAV_MSG:
                    rep.violations.append(f"{t:.1f}s 화이트리스트 밖 프레임 변경: {msg}")
                if gw.state is not GwState.INJECT:
                    rep.violations.append(f"{t:.1f}s INJECT 아닌 상태에서 삽입")
                if oem_nav:
                    rep.violations.append(f"{t:.1f}s 순정 안내 중 삽입")
                if not (app_alive and link_ok) and gw._last_hb is not None and t - gw._last_hb > gw.hb_timeout_s:
                    rep.violations.append(f"{t:.1f}s 하트비트 끊긴 뒤 삽입")

        # 실제로 HUD에 나가는 것 = 게이트웨이 출력 기준
        if gw.state is GwState.INJECT and gw.active_guidance:
            effective = gw.active_guidance
        elif (
            not mapping_verified
            and isinstance(decision, ShowGuidance)
            and gw.state is not GwState.BYPASS
            and app_alive
            and link_ok
        ):
            effective = decision  # 미검증 단계: HUD 모형에만 그림 (SIM 표시)
        elif isinstance(decision, Passthrough):
            effective = decision
        else:
            effective = Passthrough(f"게이트웨이 {gw.state.value}: {gw.last_reason}")

        key = _key(effective)
        if key != last_key:
            speed = last_state.vehicle_speed_kmh if last_state else None
            rep.snapshots.append((t, gw.state.value, effective, speed))
            rep.timeline.append(f"{t:6.1f}s  [{gw.state.value:<11}] HUD: {_describe(effective)}")
            last_key = key
    rep.gateway_log = list(gw.log)
    return rep


def _describe(d) -> str:
    if isinstance(d, ShowGuidance):
        tag = " [SIM]" if d.simulation_only else ""
        return f"{d.maneuver.value} {d.distance_text} {d.road_text} {d.info_text}".rstrip() + tag
    return f"순정 표시 ({d.reason})"


def _key(d) -> tuple:
    if isinstance(d, Passthrough):
        return ("P", d.reason.split(" (")[0])
    return ("S", d.maneuver, d.distance_text, d.road_text, d.info_text, d.simulation_only)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="W222 HUD 연동 시나리오 재생 (실차·CAN 없음)")
    ap.add_argument("scenario", type=Path)
    ap.add_argument("--mapping-verified", action="store_true", help="벤치 검증이 끝났다고 가정 (INJECT 상태 시험)")
    ap.add_argument("--png", type=Path, help="HUD 모형 PNG를 저장할 폴더")
    ap.add_argument("--font", help="한글 글꼴 경로")
    ap.add_argument("--ascii", action="store_true", help="상태가 바뀔 때마다 HUD 모형을 글자로 출력")
    a = ap.parse_args(argv)

    rep = run(load_scenario(a.scenario), mapping_verified=a.mapping_verified)
    print("== 타임라인")
    print("\n".join(rep.timeline))
    print("\n== 게이트웨이 상태 변화")
    for t, s in rep.gateway_log:
        print(f"{t:6.1f}s  {s}")
    if a.ascii:
        print("\n== HUD 모형")
        for t, st, d, spd in rep.snapshots:
            print(f"t={t:.1f}s gateway={st}")
            print(ascii_frame(d, spd))
    if a.png:
        paths = []
        for n, (t, st, d, spd) in enumerate(rep.snapshots):
            paths.append(png_frame(d, a.png / f"{n:02d}_{t:05.1f}s.png", spd, a.font))
        if paths:
            contact_sheet(paths, a.png / "contact_sheet.png")
            print(f"\nPNG {len(paths)}장 + contact_sheet.png → {a.png}")
    print(f"\n프레임 전달 {rep.forwarded_frames}, 앱 안내로 바꾼 프레임 {rep.injected_frames}")
    if rep.violations:
        print("안전 불변식 위반:")
        print("\n".join(rep.violations))
        return 1
    print("안전 불변식 위반 없음")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
