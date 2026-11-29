"""앱별 길안내 데이터를 하나의 형태로 맞춘 공통 모델.

어떤 내비 앱(TMAP UI SDK, TMAP EDC, 카카오 KNSDK, Android Auto 수신기)에서 왔든
HUD 쪽 로직은 이 NavState 하나만 본다. 차량 CAN 표현은 여기 들어오지 않는다.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Maneuver(str, Enum):
    UNKNOWN = "UNKNOWN"
    DEPART = "DEPART"
    STRAIGHT = "STRAIGHT"
    LEFT = "LEFT"
    RIGHT = "RIGHT"
    SLIGHT_LEFT = "SLIGHT_LEFT"
    SLIGHT_RIGHT = "SLIGHT_RIGHT"
    SHARP_LEFT = "SHARP_LEFT"
    SHARP_RIGHT = "SHARP_RIGHT"
    UTURN = "UTURN"
    KEEP_LEFT = "KEEP_LEFT"
    KEEP_RIGHT = "KEEP_RIGHT"
    RAMP_ON_LEFT = "RAMP_ON_LEFT"
    RAMP_ON_RIGHT = "RAMP_ON_RIGHT"
    RAMP_OFF_LEFT = "RAMP_OFF_LEFT"
    RAMP_OFF_RIGHT = "RAMP_OFF_RIGHT"
    ROUNDABOUT = "ROUNDABOUT"
    TOLLGATE = "TOLLGATE"
    WAYPOINT = "WAYPOINT"
    DESTINATION = "DESTINATION"
    DESTINATION_LEFT = "DESTINATION_LEFT"
    DESTINATION_RIGHT = "DESTINATION_RIGHT"


class SafetyKind(str, Enum):
    SPEED_CAMERA = "SPEED_CAMERA"
    SIGNAL_SPEED_CAMERA = "SIGNAL_SPEED_CAMERA"
    SIGNAL_CAMERA = "SIGNAL_CAMERA"
    MOBILE_CAMERA = "MOBILE_CAMERA"
    BOX_CAMERA = "BOX_CAMERA"
    BUS_LANE_CAMERA = "BUS_LANE_CAMERA"
    SECTION_START = "SECTION_START"
    SECTION_ACTIVE = "SECTION_ACTIVE"
    SECTION_END = "SECTION_END"
    SCHOOL_ZONE_START = "SCHOOL_ZONE_START"
    SCHOOL_ZONE_END = "SCHOOL_ZONE_END"
    SENIOR_ZONE_START = "SENIOR_ZONE_START"
    SENIOR_ZONE_END = "SENIOR_ZONE_END"
    SPEED_BUMP = "SPEED_BUMP"
    RAILWAY_CROSSING = "RAILWAY_CROSSING"
    OTHER = "OTHER"


CAMERA_KINDS = frozenset(
    {
        SafetyKind.SPEED_CAMERA,
        SafetyKind.SIGNAL_SPEED_CAMERA,
        SafetyKind.SIGNAL_CAMERA,
        SafetyKind.MOBILE_CAMERA,
        SafetyKind.BOX_CAMERA,
        SafetyKind.BUS_LANE_CAMERA,
    }
)


@dataclass(frozen=True)
class SafetyAlert:
    kind: SafetyKind
    distance_m: int | None = None
    speed_limit_kmh: int | None = None
    section_avg_kmh: int | None = None


@dataclass(frozen=True)
class NavState:
    """한 시점의 길안내 상태.

    timestamp는 수신 측 단조 시계(초)다. 오래된 상태를 걸러내는 데 쓴다.
    vehicle_speed_kmh는 참고값일 뿐이다. 실차 HUD의 현재 속도는 계기판이 직접 그린다.
    """

    source: str
    timestamp: float
    guidance_active: bool
    maneuver: Maneuver = Maneuver.UNKNOWN
    distance_m: int | None = None
    roundabout_exit_clock: int | None = None
    road_name: str = ""
    direction_name: str = ""
    road_speed_limit_kmh: int | None = None
    vehicle_speed_kmh: int | None = None
    alerts: tuple[SafetyAlert, ...] = field(default_factory=tuple)
    remain_distance_m: int | None = None
    remain_time_s: int | None = None

    @staticmethod
    def idle(source: str, timestamp: float) -> "NavState":
        return NavState(source=source, timestamp=timestamp, guidance_active=False)


def clock_to_maneuver(clock: int) -> Maneuver:
    """교차로 'n시 방향'을 화살표 종류로 바꾼다 (12시 = 직진)."""
    clock = ((clock - 1) % 12) + 1
    return {
        12: Maneuver.STRAIGHT,
        1: Maneuver.SLIGHT_RIGHT,
        2: Maneuver.SLIGHT_RIGHT,
        3: Maneuver.RIGHT,
        4: Maneuver.SHARP_RIGHT,
        5: Maneuver.SHARP_RIGHT,
        6: Maneuver.UTURN,
        7: Maneuver.SHARP_LEFT,
        8: Maneuver.SHARP_LEFT,
        9: Maneuver.LEFT,
        10: Maneuver.SLIGHT_LEFT,
        11: Maneuver.SLIGHT_LEFT,
    }[clock]
