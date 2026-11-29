"""TMAP UI SDK DriveGuide JSON → NavState.

필드 이름은 공식 TmapSDK/TmapUI_FlutterSDK 1.0.59 소스의
lib/event/data/driveguide/*.g.dart (JsonSerializable 생성 코드)에서 그대로 옮겼다.
  - DriveGuide: speed_in_kmh, limit_speed, current_road_name, show_sdi,
    first_tbt_info, first_sdi_info, remain_distance_to_destination_in_meter, ...
  - TBT: tbt_distance, tbt_turn_type, road_name, near_direction_name, main_text, ...
  - SDI: sdi_type, sdi_distance, sdi_speedlimit, sdi_is_block_section, sdi_block_average_speed, ...

회전 종류(tbt_turn_type) 문자열 → 화살표 대응은 enum 이름과 TMAP 회전코드 체계로 정한
추정값이다. 실제 주행 로그와 TMAP 화면을 맞대어 확인하기 전까지는 '미실측'으로 본다.
"""

from __future__ import annotations

import re
from typing import Any, Mapping

from ..navstate import Maneuver, NavState, SafetyAlert, SafetyKind, clock_to_maneuver

SOURCE = "tmap_uisdk"

_FIXED_TURN = {
    "turnStr": Maneuver.STRAIGHT,
    "goStraight": Maneuver.STRAIGHT,
    "turnLeft": Maneuver.LEFT,
    "turnRight": Maneuver.RIGHT,
    "turnUturn": Maneuver.UTURN,
    "turnPturn": Maneuver.UTURN,  # P턴: 표시는 유턴 계열로 단순화
    "turnLeft8": Maneuver.SHARP_LEFT,
    "turnLeft10": Maneuver.SLIGHT_LEFT,
    "turnRignt2": Maneuver.SLIGHT_RIGHT,  # SDK 원문 철자 그대로 (Rignt)
    "turnRignt4": Maneuver.SHARP_RIGHT,
    "strLeft": Maneuver.KEEP_LEFT,
    "strRight": Maneuver.KEEP_RIGHT,
    "turnStrLeft": Maneuver.KEEP_LEFT,
    "turnStrRight": Maneuver.KEEP_RIGHT,
    "roadLeft": Maneuver.KEEP_LEFT,
    "roadRight": Maneuver.KEEP_RIGHT,
    "firstLaneLeft": Maneuver.KEEP_LEFT,
    "secLaneLeft": Maneuver.KEEP_LEFT,
    "firstLaneRight": Maneuver.KEEP_RIGHT,
    "secLaneRight": Maneuver.KEEP_RIGHT,
    "firstExit": Maneuver.RAMP_OFF_RIGHT,
    "secExit": Maneuver.RAMP_OFF_RIGHT,
    "expInLeft": Maneuver.RAMP_ON_LEFT,
    "expInRight": Maneuver.RAMP_ON_RIGHT,
    "expInStr": Maneuver.STRAIGHT,
    "saexpInLeft": Maneuver.RAMP_ON_LEFT,
    "saexpInRight": Maneuver.RAMP_ON_RIGHT,
    "saexpInStr": Maneuver.STRAIGHT,
    "expOutLeft": Maneuver.RAMP_OFF_LEFT,
    "expOutRight": Maneuver.RAMP_OFF_RIGHT,
    "expOutStr": Maneuver.STRAIGHT,
    "saexpOutLeft": Maneuver.RAMP_OFF_LEFT,
    "saexpOutRight": Maneuver.RAMP_OFF_RIGHT,
    "saexpOutStr": Maneuver.STRAIGHT,
    "underIn": Maneuver.STRAIGHT,
    "overIn": Maneuver.STRAIGHT,
    "underOut": Maneuver.STRAIGHT,
    "overOut": Maneuver.STRAIGHT,
    "tunnelIn": Maneuver.STRAIGHT,
    "bridge": Maneuver.STRAIGHT,
    "hipassLeft": Maneuver.TOLLGATE,
    "hipassRight": Maneuver.TOLLGATE,
    "hipassCenter": Maneuver.TOLLGATE,
    "tolExp": Maneuver.TOLLGATE,
    "tolNormal": Maneuver.TOLLGATE,
    "destStr": Maneuver.DESTINATION,
    "goal": Maneuver.DESTINATION,
    "destLeft": Maneuver.DESTINATION_LEFT,
    "destRight": Maneuver.DESTINATION_RIGHT,
    "start": Maneuver.DEPART,
}

# sdi_type 문자열 → 안전 정보 종류.
# 공식 enum의 선언 순서(0부터)가 TMAP nSdiType 번호와 같다는 점은 DayzHUD의
# 카카오→TMAP 대응표(19 철길, 20 어린이보호구역, 22 과속방지턱 등)와 교차 확인했다.
_SDI = {
    "speedAccidentPos": SafetyKind.SIGNAL_SPEED_CAMERA,  # 0: 신호·과속 겸용
    "speedLimitPos": SafetyKind.SPEED_CAMERA,  # 1: 고정식 과속
    "speedBlockStartPos": SafetyKind.SECTION_START,  # 2
    "speedBlockEndPos": SafetyKind.SECTION_END,  # 3
    "speedBlockMidPos": SafetyKind.SECTION_ACTIVE,  # 4
    "signalAccidentPos": SafetyKind.SIGNAL_CAMERA,  # 6
    "speedLimitDangerousArea": SafetyKind.MOBILE_CAMERA,  # 7
    "boxSpeedLimitPos": SafetyKind.BOX_CAMERA,  # 8
    "busLane": SafetyKind.BUS_LANE_CAMERA,  # 9
    "railwayCrossing": SafetyKind.RAILWAY_CROSSING,  # 19
    "schoolZoneStart": SafetyKind.SCHOOL_ZONE_START,  # 20
    "schoolZoneEnd": SafetyKind.SCHOOL_ZONE_END,  # 21
    "speedbump": SafetyKind.SPEED_BUMP,  # 22
    "elderStart": SafetyKind.SENIOR_ZONE_START,
    "elderEnd": SafetyKind.SENIOR_ZONE_END,
}

_CLOCK = re.compile(r"^(turnDir|dir|startdir|via)(\d{1,2})$")


def turn_type_to_maneuver(turn_type: str | None) -> tuple[Maneuver, int | None]:
    """(화살표, 회전교차로 출구 시각) 반환."""
    if not turn_type:
        return Maneuver.UNKNOWN, None
    if turn_type in _FIXED_TURN:
        return _FIXED_TURN[turn_type], None
    m = _CLOCK.match(turn_type)
    if m:
        prefix, n = m.group(1), int(m.group(2))
        if prefix == "turnDir":  # 회전교차로 n시 방향 (추정)
            return Maneuver.ROUNDABOUT, n
        if prefix == "dir":
            return clock_to_maneuver(n), None
        if prefix == "startdir":
            return Maneuver.DEPART, None
        if prefix == "via":
            return Maneuver.WAYPOINT, None
    return Maneuver.UNKNOWN, None


def _pos_int(v: Any) -> int | None:
    try:
        i = int(v)
    except (TypeError, ValueError):
        return None
    return i if i >= 0 else None


def _alert(sdi: Mapping[str, Any] | None) -> SafetyAlert | None:
    if not sdi:
        return None
    kind = _SDI.get(sdi.get("sdi_type", ""), SafetyKind.OTHER)
    if kind is SafetyKind.OTHER:
        return None
    limit = _pos_int(sdi.get("sdi_speedlimit"))
    avg = None
    if sdi.get("sdi_is_block_section"):
        kind = SafetyKind.SECTION_ACTIVE if kind is SafetyKind.SECTION_START else kind
        avg = _pos_int(sdi.get("sdi_block_average_speed"))
        limit = limit or _pos_int(sdi.get("sdi_block_speed"))
    return SafetyAlert(
        kind=kind,
        distance_m=_pos_int(sdi.get("sdi_distance")),
        speed_limit_kmh=limit or None,
        section_avg_kmh=avg,
    )


def parse(payload: Mapping[str, Any], timestamp: float) -> NavState:
    tbt = payload.get("first_tbt_info") or {}
    if not payload.get("has_tbt_info", bool(tbt)) or not tbt:
        # 안내 없이 달리는 중(안전운행)이어도 SDI·제한속도는 쓸 수 있다.
        alerts = tuple(a for a in (_alert(payload.get("first_sdi_info")),) if a)
        return NavState(
            source=SOURCE,
            timestamp=timestamp,
            guidance_active=False,
            road_name=payload.get("current_road_name", ""),
            road_speed_limit_kmh=_pos_int(payload.get("limit_speed")) or None,
            vehicle_speed_kmh=_pos_int(payload.get("speed_in_kmh")),
            alerts=alerts if payload.get("show_sdi") else (),
        )

    maneuver, rb = turn_type_to_maneuver(tbt.get("tbt_turn_type"))
    direction = (
        tbt.get("near_direction_name")
        or tbt.get("mid_direction_name")
        or tbt.get("far_direction_name")
        or tbt.get("cross_name")
        or ""
    )
    alerts = []
    if payload.get("show_sdi"):
        for key in ("first_sdi_info", "second_sdi_info"):
            a = _alert(payload.get(key))
            if a:
                alerts.append(a)
    return NavState(
        source=SOURCE,
        timestamp=timestamp,
        guidance_active=True,
        maneuver=maneuver,
        roundabout_exit_clock=rb,
        distance_m=_pos_int(tbt.get("tbt_distance")),
        road_name=tbt.get("road_name") or payload.get("current_road_name", ""),
        direction_name=direction,
        road_speed_limit_kmh=_pos_int(payload.get("limit_speed")) or None,
        vehicle_speed_kmh=_pos_int(payload.get("speed_in_kmh")),
        alerts=tuple(alerts),
        remain_distance_m=_pos_int(payload.get("remain_distance_to_destination_in_meter")),
        remain_time_s=_pos_int(payload.get("remain_time_to_destination_in_sec")),
    )
