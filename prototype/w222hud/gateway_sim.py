"""COMAND ↔ 계기판 사이에 끼우는 게이트웨이의 상태 기계 시뮬레이션.

실제 CAN 장치를 열지 않는다. 프레임 ID는 정수가 아니라 기호(str)로만 다룬다.
W222의 길안내 메시지 ID·배치를 아무도 공개적으로 확인하지 않았기 때문에,
여기서 실제 같은 숫자를 지어내면 그대로 실차에 쓰일 위험이 있다.

상태
  BYPASS      : 릴레이가 풀려 COMAND와 계기판이 전선으로 바로 연결 (전원 꺼짐·고장 시 기본)
  PASSTHROUGH : MCU가 모든 프레임을 바이트 그대로 전달
  INJECT      : 화이트리스트에 있는 길안내 프레임만 앱 안내로 바꿔 전달

안전 불변식 (tests/test_gateway.py가 확인)
  - 화이트리스트 밖의 프레임은 어떤 상태에서도 바이트 그대로 나간다.
  - 하트비트가 hb_timeout_s 넘게 끊기면 다음 프레임부터 삽입을 멈춘다.
  - 내부 고장이 나면 BYPASS로 가고, 사람이 재시작하기 전에는 돌아오지 않는다.
  - 결정이 simulation_only면 INJECT로 가지 않는다.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from .policy import Decision, Passthrough, ShowGuidance


class GwState(str, Enum):
    BYPASS = "BYPASS"
    PASSTHROUGH = "PASSTHROUGH"
    INJECT = "INJECT"


@dataclass(frozen=True)
class Frame:
    msg: str  # 기호 이름. 예: "COMAND_NAV_GUIDANCE" (가상), "ADAS_WARNING" (가상)
    data: bytes
    t: float = 0.0


class SymbolicNavEncoder:
    """안내 내용을 기호 프레임으로 바꾼다. 실제 벤츠 바이트 배치가 아니다."""

    def __init__(self, nav_msgs: frozenset[str]):
        self.nav_msgs = nav_msgs

    def encode(self, msg: str, g: ShowGuidance, t: float) -> Frame:
        text = f"{g.maneuver.value}|{g.distance_text}|{g.road_text}|{g.info_text}"
        return Frame(msg=msg, data=("SIM:" + text).encode("utf-8"), t=t)


@dataclass
class GatewaySim:
    nav_msgs: frozenset[str]
    hb_timeout_s: float = 1.0
    state: GwState = GwState.BYPASS
    latched_fault: str | None = None
    _last_hb: float | None = None
    _guidance: ShowGuidance | None = None
    log: list[tuple[float, str]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.encoder = SymbolicNavEncoder(self.nav_msgs)

    # ---- 입력 ----
    def boot(self, t: float, self_test_ok: bool = True) -> None:
        if self_test_ok and self.latched_fault is None:
            self._set(GwState.PASSTHROUGH, t, "부팅 자가진단 통과")
        else:
            self._set(GwState.BYPASS, t, "자가진단 실패")

    def heartbeat(self, t: float) -> None:
        self._last_hb = t

    def command(self, d: Decision, t: float) -> None:
        if self.state is GwState.BYPASS:
            return
        if isinstance(d, ShowGuidance) and not d.simulation_only and self._hb_ok(t):
            self._guidance = d
            self._set(GwState.INJECT, t, "앱 안내 삽입 시작")
        else:
            self._guidance = None
            reason = d.reason if isinstance(d, Passthrough) else "시뮬레이션 전용(미검증 매핑)"
            self._set(GwState.PASSTHROUGH, t, reason)

    def fault(self, t: float, what: str) -> None:
        self.latched_fault = what
        self._guidance = None
        self._set(GwState.BYPASS, t, f"고장: {what} → 릴레이 해제, 직결")

    # ---- 전달 ----
    def forward(self, f: Frame) -> Frame:
        if self.state is GwState.INJECT and not self._hb_ok(f.t):
            self._guidance = None
            self._set(GwState.PASSTHROUGH, f.t, "하트비트 끊김 → 삽입 중지")
        if self.state is GwState.INJECT and f.msg in self.nav_msgs and self._guidance:
            return self.encoder.encode(f.msg, self._guidance, f.t)
        return f

    # ---- 내부 ----
    def _hb_ok(self, t: float) -> bool:
        return self._last_hb is not None and (t - self._last_hb) <= self.hb_timeout_s

    @property
    def active_guidance(self) -> ShowGuidance | None:
        """지금 계기판 쪽으로 실제 삽입 중인 안내 (INJECT가 아니면 None)."""
        return self._guidance if self.state is GwState.INJECT else None

    @property
    def last_reason(self) -> str:
        return self.log[-1][1].split(": ", 1)[-1] if self.log else ""

    def _set(self, s: GwState, t: float, why: str) -> None:
        if s is not self.state:
            self.log.append((t, f"{self.state.value} → {s.value}: {why}"))
            self.state = s
