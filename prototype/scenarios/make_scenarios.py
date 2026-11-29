"""시험용 시나리오 JSONL을 만든다. 값은 가상의 주행이며 실측 데이터가 아니다.

python3 scenarios/make_scenarios.py   (prototype 폴더에서)
"""

import json
from pathlib import Path

HERE = Path(__file__).parent


def tbt(turn, dist, road, direction=""):
    return {"tbt_distance": dist, "tbt_turn_type": turn, "road_name": road, "near_direction_name": direction}


def sdi(kind, dist, limit=-1, block=False, avg=-1):
    return {
        "sdi_type": kind,
        "sdi_distance": dist,
        "sdi_speedlimit": limit,
        "sdi_is_block_section": block,
        "sdi_block_average_speed": avg,
    }


def guide(t, first_tbt=None, speed=40, limit=50, first_sdi=None, remain=5200):
    p = {
        "speed_in_kmh": speed,
        "limit_speed": limit,
        "current_road_name": first_tbt["road_name"] if first_tbt else "",
        "has_tbt_info": first_tbt is not None,
        "show_sdi": first_sdi is not None,
        "remain_distance_to_destination_in_meter": remain,
        "remain_time_to_destination_in_sec": int(remain / 10),
    }
    if first_tbt:
        p["first_tbt_info"] = first_tbt
    if first_sdi:
        p["first_sdi_info"] = first_sdi
    return {"t": round(t, 2), "source": "tmap_uisdk", "payload": p}


def tmap_city():
    rows = [guide(0.0, None, speed=0)]
    # 1~6초: 우회전 접근 + 과속카메라
    for i, t in enumerate(range(1, 7)):
        d = 850 - i * 150
        cam = sdi("speedLimitPos", max(0, d - 150), 50) if 3 <= t <= 5 else None
        rows.append(guide(t, tbt("turnRight", d, "테헤란로", "강남역"), speed=48, first_sdi=cam))
    # 7~11초: 좌회전 + 어린이보호구역
    for i, t in enumerate(range(7, 12)):
        rows.append(
            guide(t, tbt("turnLeft", 1200 - i * 90, "역삼로", "선릉역"), speed=29, limit=30,
                  first_sdi=sdi("schoolZoneStart", max(0, 250 - i * 80), 30))
        )
    rows.append({"t": 8.5, "event": "oem_guidance_on"})
    rows.append({"t": 10.5, "event": "oem_guidance_off"})
    # 12~16초: 고속도로 진출 + 구간단속 중
    for i, t in enumerate(range(12, 17)):
        rows.append(
            guide(t, tbt("expOutRight", 2300 - i * 30, "올림픽대로", "잠실"), speed=78, limit=80,
                  first_sdi=sdi("speedBlockMidPos", 3500, 80, block=True, avg=77))
        )
    rows.append({"t": 13.5, "event": "link_loss"})
    rows.append({"t": 15.2, "event": "link_restore"})
    # 17초 앱 멈춤 → 21초 재시작
    rows.append(guide(17, tbt("turnUturn", 300, "잠실로"), speed=35))
    rows.append({"t": 17.3, "event": "app_crash"})
    rows.append({"t": 21.0, "event": "app_restart"})
    for t in (21.5, 22.5, 23.5):
        rows.append(guide(t, tbt("turnUturn", int(300 - (t - 21.5) * 100), "잠실로"), speed=30))
    rows.append({"t": 24.0, "event": "gateway_fault"})
    for t in (24.5, 25.5):
        rows.append(guide(t, tbt("destRight", 50, "잠실로"), speed=15, remain=50))
    return rows


def aa_kakao():
    """Headunit Revived NAVIGATION_UPDATE extras 형식 (폰 카카오내비 → Android Auto)."""
    rows = []
    for t in range(0, 6):
        rows.append({"t": t, "source": "aa_hur", "payload": {
            "distance_meters": 600 - t * 100, "next_event_type": 4, "turn_side": 2, "road": "판교역로"}})
    for t in range(6, 10):
        rows.append({"t": t, "source": "aa_hur", "payload": {
            "distance_meters": 1500 - (t - 6) * 200, "next_event_type": 8, "turn_side": 1, "road": "경부고속도로 서울방향"}})
    for t in range(10, 13):
        rows.append({"t": t, "source": "aa_hur", "payload": {
            "distance_meters": 400, "next_event_type": 13, "turn_side": 3, "turn_number": 2, "road": "회전교차로"}})
    rows.append({"t": 13, "source": "aa_hur", "payload": {"distance_meters": -1, "next_event_type": 0}})
    return rows


def kakao_sdk():
    rows = []
    for t in range(0, 5):
        rows.append({"t": t, "source": "kakao_knsdk", "payload": {
            "guiding": True, "rg_code": 1, "dist": 500 - t * 100, "road_name": "분당수서로", "dir_name": "수서",
            "speed": 55, "safeties": [{"code": "KNSafetyCode_SpeedViolationCamera", "dist": 400 - t * 100, "speed_limit": 60}]}})
    for t in range(5, 8):
        rows.append({"t": t, "source": "kakao_knsdk", "payload": {
            "guiding": True, "rg_code": 20, "dist": 300, "road_name": "내곡로", "speed": 40,
            "safeties": [{"code": "KNSafetyCode_ChildrenProtectionZone", "dist": 120, "speed_limit": 30}]}})
    rows.append({"t": 8, "source": "kakao_knsdk", "payload": {"guiding": False, "speed": 0}})
    return rows


def write(name, rows):
    with open(HERE / name, "w", encoding="utf-8") as fh:
        fh.write("// 가상 시나리오. scenarios/make_scenarios.py가 만든다. 실측 데이터 아님.\n")
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    write("tmap_city.jsonl", tmap_city())
    write("aa_kakao.jsonl", aa_kakao())
    write("kakao_sdk.jsonl", kakao_sdk())
    print("ok")
