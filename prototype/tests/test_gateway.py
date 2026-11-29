from pathlib import Path

from w222hud.gateway_sim import Frame, GatewaySim, GwState
from w222hud.navstate import Maneuver
from w222hud.policy import Passthrough, ShowGuidance
from w222hud.scenario import load_scenario, run

NAV = "SIM_NAV"
G = ShowGuidance(Maneuver.LEFT, "300m", "역삼로", "", None, simulation_only=False)
SCEN = Path(__file__).parent.parent / "scenarios"


def _gw():
    gw = GatewaySim(nav_msgs=frozenset({NAV}))
    gw.boot(0.0)
    return gw


def test_boot_is_passthrough_and_frames_untouched():
    gw = _gw()
    assert gw.state is GwState.PASSTHROUGH
    f = Frame("SIM_ADAS", b"\x01\x02", 0.1)
    assert gw.forward(f) is f


def test_inject_only_whitelisted():
    gw = _gw()
    gw.heartbeat(0.0)
    gw.command(G, 0.0)
    assert gw.state is GwState.INJECT
    other = Frame("SIM_ADAS", b"\xAA", 0.1)
    assert gw.forward(other) is other
    nav = gw.forward(Frame(NAV, b"orig", 0.1))
    assert nav.data.startswith(b"SIM:LEFT|300m")


def test_heartbeat_loss_stops_injection():
    gw = _gw()
    gw.heartbeat(0.0)
    gw.command(G, 0.0)
    f = Frame(NAV, b"orig", 1.2)  # 하트비트 1.0초 초과
    assert gw.forward(f) is f
    assert gw.state is GwState.PASSTHROUGH


def test_simulation_only_never_injects():
    gw = _gw()
    gw.heartbeat(0.0)
    gw.command(ShowGuidance(Maneuver.LEFT, "1km", "", "", None, simulation_only=True), 0.0)
    assert gw.state is GwState.PASSTHROUGH


def test_fault_latches_bypass():
    gw = _gw()
    gw.heartbeat(0.0)
    gw.command(G, 0.0)
    gw.fault(0.5, "watchdog")
    assert gw.state is GwState.BYPASS
    gw.heartbeat(0.6)
    gw.command(G, 0.6)
    assert gw.state is GwState.BYPASS
    f = Frame(NAV, b"orig", 0.7)
    assert gw.forward(f) is f


def test_passthrough_decision_returns_to_passthrough():
    gw = _gw()
    gw.heartbeat(0.0)
    gw.command(G, 0.0)
    gw.command(Passthrough("순정 우선"), 0.1)
    assert gw.state is GwState.PASSTHROUGH


def test_scenarios_have_no_safety_violations():
    for name in ("tmap_city.jsonl", "aa_kakao.jsonl", "kakao_sdk.jsonl"):
        for verified in (False, True):
            rep = run(load_scenario(SCEN / name), mapping_verified=verified)
            assert rep.violations == [], (name, verified, rep.violations)
            if not verified:
                assert rep.injected_frames == 0


def test_tmap_scenario_reaches_each_fallback():
    rep = run(load_scenario(SCEN / "tmap_city.jsonl"), mapping_verified=True)
    log = "\n".join(s for _, s in rep.gateway_log)
    assert "순정 내비 안내 중" in log
    assert "하트비트 끊김" in log
    assert "고장" in log and rep.gateway_log[-1][1].endswith("직결")
    assert rep.injected_frames > 0
