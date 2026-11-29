"""Android Auto 수신기(Headunit Revived) 길안내 브로드캐스트 → NavState.

Headunit Revived(AGPL-3.0)는 올인원에서 Android Auto 수신기로 돌면서
폰 내비가 보낸 계기판용 안내를 브로드캐스트로 다시 내보낸다.
  action: com.andrerinas.headunitrevived.NAVIGATION_UPDATE
  extras: distance_meters, time_seconds, road, current_road, next_event_type,
          action_text, turn_side, turn_number, turn_angle,
          total_distance_meters, total_time_seconds, estimated_arrival
  (contract/.../HeadUnitIntent.kt 에서 확인)

next_event_type은 AA 프로토콜의 NextTurnDetail.NextEvent 값이고 turn_side는
1=왼쪽, 2=오른쪽, 3=미지정이다 (aasdk NavigationNextTurnEvent.proto와 같음).
Android Auto 계기판 채널에는 제한속도·단속카메라 필드가 없다. 그래서 이 경로는
화살표·거리·도로명만 준다.
"""

from __future__ import annotations

from typing import Any, Mapping

from ..navstate import Maneuver, NavState

SOURCE = "aa_hur"

LEFT, RIGHT = 1, 2

# NextEvent: UNKNOWN=0 DEPART=1 NAME_CHANGE=2 SLIGHT_TURN=3 TURN=4 SHARP_TURN=5 U_TURN=6
# ON_RAMP=7 OFF_RAMP=8 FORK=9 MERGE=10 ROUNDABOUT_ENTER=11 ROUNDABOUT_EXIT=12
# ROUNDABOUT_ENTER_AND_EXIT=13 STRAIGHT=14 FERRY_BOAT=16 FERRY_TRAIN=17 DESTINATION=19
_SIDED = {
    3: (Maneuver.SLIGHT_LEFT, Maneuver.SLIGHT_RIGHT),
    4: (Maneuver.LEFT, Maneuver.RIGHT),
    5: (Maneuver.SHARP_LEFT, Maneuver.SHARP_RIGHT),
    7: (Maneuver.RAMP_ON_LEFT, Maneuver.RAMP_ON_RIGHT),
    8: (Maneuver.RAMP_OFF_LEFT, Maneuver.RAMP_OFF_RIGHT),
    9: (Maneuver.KEEP_LEFT, Maneuver.KEEP_RIGHT),
    19: (Maneuver.DESTINATION_LEFT, Maneuver.DESTINATION_RIGHT),
}
_PLAIN = {
    1: Maneuver.DEPART,
    2: Maneuver.STRAIGHT,
    6: Maneuver.UTURN,
    10: Maneuver.STRAIGHT,
    11: Maneuver.ROUNDABOUT,
    12: Maneuver.ROUNDABOUT,
    13: Maneuver.ROUNDABOUT,
    14: Maneuver.STRAIGHT,
}


def _int(v: Any) -> int | None:
    try:
        i = int(v)
    except (TypeError, ValueError):
        return None
    return i if i >= 0 else None


def event_to_maneuver(event: int, side: int | None) -> Maneuver:
    if event in _SIDED:
        left, right = _SIDED[event]
        if side == LEFT:
            return left
        if side == RIGHT:
            return right
        return Maneuver.DESTINATION if event == 19 else Maneuver.UNKNOWN
    return _PLAIN.get(event, Maneuver.UNKNOWN)


def parse(extras: Mapping[str, Any], timestamp: float) -> NavState:
    distance = _int(extras.get("distance_meters"))
    event = _int(extras.get("next_event_type")) or 0
    if distance is None and event == 0:
        return NavState.idle(SOURCE, timestamp)
    maneuver = event_to_maneuver(event, _int(extras.get("turn_side")))
    rb = None
    if maneuver is Maneuver.ROUNDABOUT:
        n = _int(extras.get("turn_number"))
        rb = n if n else None  # 출구 번호. 시각(clock)과는 다름 — 표시용으로만 씀
    return NavState(
        source=SOURCE,
        timestamp=timestamp,
        guidance_active=True,
        maneuver=maneuver,
        roundabout_exit_clock=rb,
        distance_m=distance,
        road_name=extras.get("road") or extras.get("current_road") or "",
        remain_distance_m=_int(extras.get("total_distance_meters")),
        remain_time_s=_int(extras.get("total_time_seconds")),
    )
