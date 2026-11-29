from w222hud.adapters import aa_hur, kakao_knsdk, tmap_uisdk
from w222hud.navstate import Maneuver, SafetyKind


def test_tmap_turn_and_camera():
    p = {
        "speed_in_kmh": 48,
        "limit_speed": 50,
        "has_tbt_info": True,
        "show_sdi": True,
        "first_tbt_info": {"tbt_distance": 420, "tbt_turn_type": "turnRight", "road_name": "테헤란로", "near_direction_name": "강남역"},
        "first_sdi_info": {"sdi_type": "speedLimitPos", "sdi_distance": 270, "sdi_speedlimit": 50},
        "remain_distance_to_destination_in_meter": 5000,
    }
    s = tmap_uisdk.parse(p, 1.0)
    assert s.guidance_active
    assert s.maneuver is Maneuver.RIGHT
    assert s.distance_m == 420
    assert s.direction_name == "강남역"
    assert s.road_speed_limit_kmh == 50
    assert s.alerts[0].kind is SafetyKind.SPEED_CAMERA
    assert s.alerts[0].speed_limit_kmh == 50


def test_tmap_school_zone_and_section():
    p = {
        "has_tbt_info": True,
        "show_sdi": True,
        "first_tbt_info": {"tbt_distance": 900, "tbt_turn_type": "turnLeft", "road_name": "역삼로"},
        "first_sdi_info": {"sdi_type": "schoolZoneStart", "sdi_distance": 100, "sdi_speedlimit": 30},
        "second_sdi_info": {"sdi_type": "speedBlockMidPos", "sdi_distance": 3000, "sdi_speedlimit": 80,
                            "sdi_is_block_section": True, "sdi_block_average_speed": 77},
    }
    s = tmap_uisdk.parse(p, 0)
    kinds = [a.kind for a in s.alerts]
    assert kinds == [SafetyKind.SCHOOL_ZONE_START, SafetyKind.SECTION_ACTIVE]
    assert s.alerts[1].section_avg_kmh == 77


def test_tmap_no_tbt_is_not_guidance():
    s = tmap_uisdk.parse({"has_tbt_info": False, "speed_in_kmh": 30, "limit_speed": 60}, 0)
    assert not s.guidance_active
    assert s.road_speed_limit_kmh == 60


def test_tmap_clock_and_roundabout():
    assert tmap_uisdk.turn_type_to_maneuver("dir9") == (Maneuver.LEFT, None)
    assert tmap_uisdk.turn_type_to_maneuver("turnDir3") == (Maneuver.ROUNDABOUT, 3)
    assert tmap_uisdk.turn_type_to_maneuver("turnRignt2")[0] is Maneuver.SLIGHT_RIGHT
    assert tmap_uisdk.turn_type_to_maneuver("noticeRock")[0] is Maneuver.UNKNOWN


def test_kakao_codes():
    assert kakao_knsdk.rg_code_to_maneuver(1)[0] is Maneuver.LEFT
    assert kakao_knsdk.rg_code_to_maneuver(3)[0] is Maneuver.UTURN
    assert kakao_knsdk.rg_code_to_maneuver(20)[0] is Maneuver.RIGHT  # 3시
    assert kakao_knsdk.rg_code_to_maneuver(31) == (Maneuver.ROUNDABOUT, 2)
    assert kakao_knsdk.rg_code_to_maneuver(9)[0] is Maneuver.UNKNOWN  # 고속도로 진출: 미확인
    s = kakao_knsdk.parse({"guiding": True, "rg_code": 2, "dist": 150, "safeties": [
        {"code": "KNSafetyCode_ChildrenProtectionZone", "dist": 80, "speed_limit": 30}]}, 0)
    assert s.maneuver is Maneuver.RIGHT and s.alerts[0].kind is SafetyKind.SCHOOL_ZONE_START


def test_aa_events():
    s = aa_hur.parse({"distance_meters": 300, "next_event_type": 4, "turn_side": 1, "road": "판교역로"}, 0)
    assert s.maneuver is Maneuver.LEFT and s.distance_m == 300 and s.road_name == "판교역로"
    assert aa_hur.event_to_maneuver(8, 2) is Maneuver.RAMP_OFF_RIGHT
    assert aa_hur.event_to_maneuver(6, 3) is Maneuver.UTURN
    assert aa_hur.event_to_maneuver(4, 3) is Maneuver.UNKNOWN
    assert not aa_hur.parse({"distance_meters": -1, "next_event_type": 0}, 0).guidance_active
    # AA 계기판 채널에는 안전 정보가 없다
    assert aa_hur.parse({"distance_meters": 10, "next_event_type": 14}, 0).alerts == ()
