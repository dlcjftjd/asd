"""카카오내비 SDK(KNSDK) 안내값 → NavState.

KNSDK는 앱 안에서 길안내 엔진을 직접 돌리는 방식이다. 안드로이드 쪽 브리지 앱이
KNGuidance 델리게이트(RouteGuide / Location / Safety)에서 받은 값을 아래 JSON으로
보낸다고 가정한다 (이 형식은 이 프로토타입이 정한 것이다).

    {"guiding": true, "rg_code": 1, "dist": 320, "road_name": "...", "dir_name": "...",
     "speed": 42, "safeties": [{"code": "KNSafetyCode_SpeedViolationCamera",
                                 "dist": 250, "speed_limit": 50}]}

KNRGCode 번호 대응은 DayzHUD PLAN.md의 실측 표(2026-10-30)를 따랐다. 공식 문서로
확인한 값이 아니다. 고속도로 진출입(7~12, 42~49)은 좌우 구분을 아직 확인하지 못해
UNKNOWN으로 둔다.
"""

from __future__ import annotations

from typing import Any, Mapping

from ..navstate import Maneuver, NavState, SafetyAlert, SafetyKind, clock_to_maneuver

SOURCE = "kakao_knsdk"

_RG = {
    0: Maneuver.STRAIGHT,
    82: Maneuver.KEEP_LEFT,
    83: Maneuver.KEEP_RIGHT,
    1: Maneuver.LEFT,
    2: Maneuver.RIGHT,
    3: Maneuver.UTURN,
    5: Maneuver.KEEP_LEFT,
    6: Maneuver.KEEP_RIGHT,
    100: Maneuver.DEPART,
    101: Maneuver.DESTINATION,
    1000: Maneuver.WAYPOINT,
}

_SAFETY = {
    "SignalAndSpeedViolationCamera": SafetyKind.SIGNAL_SPEED_CAMERA,
    "SignalAndSpeedViolationBackwardCamera": SafetyKind.SIGNAL_SPEED_CAMERA,
    "SpeedViolationCamera": SafetyKind.SPEED_CAMERA,
    "SpeedViolationBackwardCamera": SafetyKind.SPEED_CAMERA,
    "SpeedViolationSectionInCamera": SafetyKind.SECTION_START,
    "SpeedViolationSectionInOnlyCamera": SafetyKind.SECTION_START,
    "SpeedViolationSectionOutCamera": SafetyKind.SECTION_END,
    "SpeedViolationSectionOutOnlyCamera": SafetyKind.SECTION_END,
    "SpeedViolationSection": SafetyKind.SECTION_ACTIVE,
    "SpeedViolationSectionHalf": SafetyKind.SECTION_ACTIVE,
    "SignalViolationCamera": SafetyKind.SIGNAL_CAMERA,
    "MovableSpeedViolationCamera": SafetyKind.MOBILE_CAMERA,
    "BoxedSpeedViolationCamera": SafetyKind.BOX_CAMERA,
    "BuslaneViolationCamera": SafetyKind.BUS_LANE_CAMERA,
    "RailroadCrossing": SafetyKind.RAILWAY_CROSSING,
    "ChildrenProtectionZone": SafetyKind.SCHOOL_ZONE_START,
    "Hump": SafetyKind.SPEED_BUMP,
}


def rg_code_to_maneuver(code: int) -> tuple[Maneuver, int | None]:
    if code in _RG:
        return _RG[code], None
    if 18 <= code <= 29:  # 1~12시 방향
        return clock_to_maneuver(code - 17), None
    if 30 <= code <= 41:  # 회전교차로 1~12시
        return Maneuver.ROUNDABOUT, code - 29
    if 70 <= code <= 81:
        return Maneuver.ROUNDABOUT, code - 69
    return Maneuver.UNKNOWN, None


def _int(v: Any) -> int | None:
    try:
        i = int(v)
    except (TypeError, ValueError):
        return None
    return i if i >= 0 else None


def parse(payload: Mapping[str, Any], timestamp: float) -> NavState:
    alerts = []
    for s in payload.get("safeties") or ():
        kind = _SAFETY.get(str(s.get("code", "")).removeprefix("KNSafetyCode_"))
        if kind is None:
            continue
        alerts.append(
            SafetyAlert(
                kind=kind,
                distance_m=_int(s.get("dist")),
                speed_limit_kmh=_int(s.get("speed_limit")) or None,
                section_avg_kmh=_int(s.get("section_avg_speed")) or None,
            )
        )
    if not payload.get("guiding"):
        return NavState(
            source=SOURCE,
            timestamp=timestamp,
            guidance_active=False,
            vehicle_speed_kmh=_int(payload.get("speed")),
            alerts=tuple(alerts),
        )
    maneuver, rb = rg_code_to_maneuver(int(payload.get("rg_code", -1)))
    return NavState(
        source=SOURCE,
        timestamp=timestamp,
        guidance_active=True,
        maneuver=maneuver,
        roundabout_exit_clock=rb,
        distance_m=_int(payload.get("dist")),
        road_name=payload.get("road_name", ""),
        direction_name=payload.get("dir_name", ""),
        vehicle_speed_kmh=_int(payload.get("speed")),
        alerts=tuple(alerts),
        remain_distance_m=_int(payload.get("remain_dist")),
        remain_time_s=_int(payload.get("remain_time")),
    )
