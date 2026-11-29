"""HUD에 무엇을 띄울지(또는 띄우지 않을지) 정하는 안전 규칙.

원칙
1. 의심스러우면 아무것도 넣지 않는다 → 계기판·HUD는 순정 동작 그대로.
2. 순정 내비가 안내 중이면 순정이 우선이다.
3. 오래된 안내(TTL 초과)는 버린다. 앱이 죽거나 통신이 끊기면 자연히 TTL에 걸린다.
4. 제한속도·단속카메라는 '글자'로만 보여 준다. 차량의 제한속도 신호(교통표지 인식,
   속도제한 보조 등 운전자 보조 기능이 읽을 수 있는 값)로는 절대 넣지 않는다.
5. 현재 속도는 계기판이 이미 HUD에 그린다. 앱 값을 넣지 않는다.
"""

from __future__ import annotations

from dataclasses import dataclass

from .navstate import CAMERA_KINDS, Maneuver, NavState, SafetyAlert, SafetyKind

# 차량 제한속도 신호로 값을 넣는 기능은 설계에서 뺐다. 바꾸지 말 것.
INJECT_SPEED_LIMIT_SIGNAL = False

DEFAULT_TTL_S = 2.0
CAMERA_SHOW_WITHIN_M = 600


@dataclass(frozen=True)
class VehicleContext:
    """차량 쪽 상태. 실차에서는 수동 관측(listen-only)으로만 채운다."""

    oem_guidance_active: bool = False  # 순정 COMAND가 길안내 중인지
    mapping_verified: bool = False  # 계기판이 받아들이는 메시지 형식을 벤치에서 검증했는지


@dataclass(frozen=True)
class Passthrough:
    reason: str


@dataclass(frozen=True)
class ShowGuidance:
    maneuver: Maneuver
    distance_text: str
    road_text: str
    info_text: str  # 안전 정보 한 줄 (없으면 "")
    roundabout_exit_clock: int | None
    simulation_only: bool  # True면 HUD 모형에만 그리고 게이트웨이는 삽입하지 않는다


Decision = Passthrough | ShowGuidance


def format_distance(m: int | None) -> str:
    if m is None:
        return ""
    if m < 1000:
        step = 50 if m >= 300 else 10
        return f"{int(round(m / step) * step)}m"
    km = m / 1000
    return f"{km:.1f}km" if km < 10 else f"{int(round(km))}km"


_ALERT_LABEL = {
    SafetyKind.SPEED_CAMERA: "과속단속",
    SafetyKind.SIGNAL_SPEED_CAMERA: "신호·과속",
    SafetyKind.SIGNAL_CAMERA: "신호단속",
    SafetyKind.MOBILE_CAMERA: "이동식단속",
    SafetyKind.BOX_CAMERA: "박스형단속",
    SafetyKind.BUS_LANE_CAMERA: "버스전용단속",
    SafetyKind.SECTION_START: "구간단속 시작",
    SafetyKind.SECTION_END: "구간단속 끝",
    SafetyKind.SCHOOL_ZONE_START: "어린이보호구역",
    SafetyKind.SENIOR_ZONE_START: "노인보호구역",
    SafetyKind.SPEED_BUMP: "과속방지턱",
    SafetyKind.RAILWAY_CROSSING: "철길건널목",
}


def _priority(a: SafetyAlert) -> int:
    if a.kind is SafetyKind.SECTION_ACTIVE:
        return 0
    if a.kind in (SafetyKind.SCHOOL_ZONE_START, SafetyKind.SENIOR_ZONE_START):
        return 1
    if a.kind in CAMERA_KINDS or a.kind is SafetyKind.SECTION_START:
        return 2
    return 3


def info_line(alerts: tuple[SafetyAlert, ...]) -> str:
    candidates = []
    for a in alerts:
        if a.kind in (SafetyKind.SCHOOL_ZONE_END, SafetyKind.SENIOR_ZONE_END, SafetyKind.OTHER):
            continue
        near = a.distance_m is None or a.distance_m <= CAMERA_SHOW_WITHIN_M
        if a.kind is not SafetyKind.SECTION_ACTIVE and not near:
            continue
        candidates.append(a)
    if not candidates:
        return ""
    a = min(candidates, key=_priority)
    if a.kind is SafetyKind.SECTION_ACTIVE:
        parts = ["구간단속"]
        if a.speed_limit_kmh:
            parts.append(f"제한 {a.speed_limit_kmh}")
        if a.section_avg_kmh is not None:
            parts.append(f"평균 {a.section_avg_kmh}")
        return " · ".join(parts)
    parts = [_ALERT_LABEL.get(a.kind, a.kind.value)]
    if a.speed_limit_kmh:
        parts.append(str(a.speed_limit_kmh))
    if a.distance_m:  # 0 = 구역 안. 거리 대신 종류·제한속도만
        parts.append(format_distance(a.distance_m))
    return " · ".join(parts)


class HudArbiter:
    def __init__(self, ttl_s: float = DEFAULT_TTL_S):
        self.ttl_s = ttl_s
        self._last: NavState | None = None

    def update(self, state: NavState) -> None:
        self._last = state

    def decide(self, now: float, vehicle: VehicleContext) -> Decision:
        s = self._last
        if s is None:
            return Passthrough("안내 데이터 없음")
        if now - s.timestamp > self.ttl_s:
            return Passthrough(f"안내 데이터 오래됨 ({now - s.timestamp:.1f}s)")
        if vehicle.oem_guidance_active:
            return Passthrough("순정 내비 안내 중 — 순정 우선")
        if not s.guidance_active:
            return Passthrough("앱 길안내 없음")
        if s.maneuver is Maneuver.UNKNOWN and s.distance_m is None:
            return Passthrough("회전 정보 없음")
        road = s.direction_name or s.road_name
        return ShowGuidance(
            maneuver=s.maneuver,
            distance_text=format_distance(s.distance_m),
            road_text=road,
            info_text=info_line(s.alerts),
            roundabout_exit_clock=s.roundabout_exit_clock,
            simulation_only=not vehicle.mapping_verified,
        )
