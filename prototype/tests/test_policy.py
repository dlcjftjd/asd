from w222hud import policy
from w222hud.navstate import Maneuver, NavState, SafetyAlert, SafetyKind
from w222hud.policy import HudArbiter, Passthrough, ShowGuidance, VehicleContext, format_distance, info_line


def _state(t=0.0, **kw):
    base = dict(source="x", timestamp=t, guidance_active=True, maneuver=Maneuver.LEFT, distance_m=320, road_name="역삼로")
    base.update(kw)
    return NavState(**base)


def test_speed_limit_signal_injection_is_disabled():
    assert policy.INJECT_SPEED_LIMIT_SIGNAL is False


def test_distance_format():
    assert format_distance(None) == ""
    assert format_distance(87) == "90m"
    assert format_distance(320) == "300m"
    assert format_distance(340) == "350m"
    assert format_distance(1240) == "1.2km"
    assert format_distance(23400) == "23km"


def test_stale_data_falls_back():
    a = HudArbiter(ttl_s=2.0)
    a.update(_state(t=0.0))
    assert isinstance(a.decide(1.9, VehicleContext()), ShowGuidance)
    d = a.decide(2.5, VehicleContext())
    assert isinstance(d, Passthrough) and "오래됨" in d.reason


def test_oem_guidance_has_priority():
    a = HudArbiter()
    a.update(_state())
    assert isinstance(a.decide(0.1, VehicleContext(oem_guidance_active=True)), Passthrough)


def test_unverified_mapping_is_simulation_only():
    a = HudArbiter()
    a.update(_state())
    assert a.decide(0.1, VehicleContext()).simulation_only
    assert not a.decide(0.1, VehicleContext(mapping_verified=True)).simulation_only


def test_alert_priority_and_text():
    alerts = (
        SafetyAlert(SafetyKind.SPEED_CAMERA, 200, 50),
        SafetyAlert(SafetyKind.SCHOOL_ZONE_START, 150, 30),
    )
    assert info_line(alerts) == "어린이보호구역 · 30 · 150m"
    assert info_line((SafetyAlert(SafetyKind.SECTION_ACTIVE, 3000, 80, 77),)) == "구간단속 · 제한 80 · 평균 77"
    assert info_line((SafetyAlert(SafetyKind.SPEED_CAMERA, 1500, 50),)) == ""  # 멀리 있으면 안 띄움
