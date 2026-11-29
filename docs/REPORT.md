# W222 순정 HUD × 안드로이드 올인원 연동 기술 타당성 조사

- 대상: 2016 Mercedes-Benz S350d L 4MATIC (W222 전기형, 국내 정식), 순정 HUD, COMAND NTG5 계열(5.2 추정), 사제 안드로이드 올인원
- 작성일: 2026-11-29
- 범위: 공개 자료, 공개 소스코드 직접 확인, 실차 연결 없는 시뮬레이션

## 검증 수준 표기

| 표기 | 뜻 |
|---|---|
| ✅ 확인 | 소스코드·공식 저장소·프로토콜 정의를 직접 열어 확인 |
| 🔶 2차 | 검색 색인·제3자 실측 기록·커뮤니티 후기 (원문을 직접 열지 못했거나 공식 문서가 아님) |
| ❓ 미확인 | 근거 없음. 추정이며 실측 필요 |
| ❌ 불가 확인 | 근거가 '안 된다'를 보여줌 |

> **조사 환경 제약**: 이 조사 환경의 네트워크 정책이 indiwork.co.kr 등 여러 사이트 직접 접속을 막았다(프록시 403). 그래서 **GAIA2 제품 페이지와 `GAIA2-NTG5_KOR.pdf` 매뉴얼 원문은 직접 열지 못했다.** GAIA2 관련 내용은 모두 검색 엔진이 색인한 요약(🔶)이다. GitHub 저장소는 모두 직접 내려받아 확인했다(✅).

---

## 0. 결론 요약

1. **순정 HUD는 독립 디스플레이가 아니다.** 계기판(IC)이 HUD 영상을 계산해 고속 영상 링크(HSVL)로 보내고, HUD는 계기판에 있는 정보만 띄운다 🔶([Automotive Tech Info, Mercedes-Benz StarTuned](https://automotivetechinfo.com/2020/08/mercedes-benz-head-up-display-eyes-forward/)). 그래서 HUD에 내비 화살표를 띄우려면 **계기판이 '순정 내비 안내'로 받아들이는 메시지를 계기판에 넣어야** 한다. 올인원이 붙어 있는 중앙 화면 LVDS는 HUD 경로가 아니다.
2. **추가 하드웨어 없는 방법은 현재 공개 근거로는 성립하지 않는다.** 확인해야 할 예외는 두 가지뿐이다.
   - (a) 차량이 순정 Smartphone Integration(코드 14U)을 지원하고 그 Android Auto가 계기판에 안내를 넘기는 경우. 전기형 W222·NTG5.1 사례에서는 HUD 연동이 안 됐다는 후기만 있다 🔶. **가능성 낮음.**
   - (b) 올인원 CAN 디코더 제조사가 '계기판 내비 표시' 기능을 펌웨어로 제공하는 경우. W222용으로 그런 기능을 내세운 제품은 찾지 못했다 ❓.
3. **데이터 쪽(티맵·카카오)은 해결된다.** 알림이나 화면 읽기가 아니라 **공식 SDK로 값을 받는 방법**이 있고, 오픈소스로 실제 동작이 검증돼 있다.
   - TMAP UI SDK: 회전 종류·거리·도로명·방면·제한속도·현재속도·단속카메라·**어린이보호구역**·구간단속 ✅ (공식 Flutter 플러그인 소스)
   - TMAP EDC SDK: 사용자가 쓰는 **TMAP 앱의 안내를 그대로** 받음. 같은 종류의 값 🔶 (DayzHUD 실측). 유료 요금제 필요.
   - 카카오 KNSDK: 앱 안 길안내 엔진. 회전·거리·카메라·어린이보호구역 🔶 (DayzHUD 실측). **카카오내비 앱 알림에는 회전 정보가 없다** ❌.
   - Android Auto 계기판 채널: 회전·거리·도로명·차로만. **제한속도·카메라 필드 자체가 없다** ✅ (aasdk 프로토콜 정의).
4. **권장 경로**: 올인원에서 TMAP SDK(또는 KNSDK)로 안내값을 받는 **브리지 앱**, 그리고 **COMAND↔계기판 사이 CAN 게이트웨이**(ESP32/STM32 듀얼 CAN과 전원 차단 시 직결 릴레이). 게이트웨이는 평소 모든 프레임을 그대로 통과시킨다. 검증된 길안내 메시지 몇 개만, 순정 내비가 쉬는 동안에만 바꿔 넣는다. 다만 **W222의 길안내 CAN 메시지(ID·버스·형식)는 공개된 곳이 없다.** 수동 관측 → 중고 계기판 벤치 시험 순서로 직접 밝혀야 하고, 이것이 전체 일정의 핵심 위험이다.
5. **GAIA2**는 이 CAN 구간을 이미 해결한 유일한 상용품이다. 하지만 공개 인터페이스가 없고, 아틀란·M2C 전용이며, 단종이다 🔶. 판매사가 UART 프로토콜을 제공해 주면 가장 빠른 지름길이 된다. 제공받지 못하면 참고용이다.
6. **제한속도·단속카메라는 '글자'로만** 보여주는 설계를 권한다. 차량 제한속도 신호로 넣으면 운전자 보조 기능(속도제한 보조 등)이 그 값을 읽을 위험이 있다. 그래서 프로토타입은 이 기능을 코드에서 막아 두었다. 현재 속도는 계기판이 이미 HUD에 그리므로 따로 보낼 필요가 없다.

---

## 1. 선행 기술·소스코드 목록

### 1.1 요청 자료 검증

| 자료 | 실제 내용 | 라이선스 | 이 과제에 쓸 수 있는 정도 |
|---|---|---|---|
| [vuvvvv/MapSniff](https://github.com/vuvvvv/MapSniff) ✅ | Flutter 앱. `NotificationListenerService`로 **구글 지도** 알림의 `android.title/text/bigText` 문자열을 읽음. 아랍어·영어 **키워드로 방향을 추정**한 뒤 HTTP POST로 라즈베리파이(ST7735 LCD)에 보냄. 커밋 3개(2026-05). | **LICENSE 파일 없음** → 기본 저작권. 코드 재사용 불가, 아이디어만 참고 | 낮음. 구글 지도 전용이고, 한국어 티맵·카카오 미지원. 문자열 키워드 방식이라 화살표가 부정확함 |
| [CitizenOneX/gmaps_nav_hud_frame](https://github.com/CitizenOneX/gmaps_nav_hud_frame) ✅ | Flutter 앱. **구글 지도** 진행 알림의 제목·내용·`subText`와 `largeIcon`(화살표 비트맵)을 Brilliant Frame 안경에 전송. 커밋 기록에 "Android 14에서 notification listener가 불안정" 언급. | BSD-3-Clause | 낮음. 구글 지도 전용. '알림 아이콘 비트맵 = 화살표' 방식은 참고할 만함 |
| GAIA2-HUD-BENZ 🔶 | 순정 HUD가 있는 벤츠 C·E·S·CLS·GLC 대상. **아틀란 3D 지도에서만** 동작. M2C-200IW 안드로이드 셋톱과 짝. 현재속도·RPM·기어(NIP) 표시, 충돌 경고 표시 언급. 매뉴얼 페이지에 **단종(Discontinued)**, 펌웨어 2021-11-15, 매뉴얼 2021-11-18, "HUD 버튼 5초 → 재부팅" 기능 추가 기록. | 상용, 비공개 | 5장 참고 |
| GAIA2-NTG5 매뉴얼 PDF | **직접 열지 못함** (네트워크 차단). 검색 색인에도 본문이 없음 | — | 핀 배치·버스·UART 형식은 ❓ |

### 1.2 추가로 찾은 선행 기술 (중요도순)

| 이름 | 확인한 내용 | 라이선스 | 재활용 |
|---|---|---|---|
| **[endofday-hub/DayzHUD](https://github.com/endofday-hub/DayzHUD)** ✅ (2026-11-27 최신) | 한국 개발자의 Android 앱. **TMAP EDC SDK / 카카오 KNSDK / 네이버지도(AA 알림)** 길안내를 BLE로 Kivic 사제 HUD에 띄움. `PLAN.md`에 실측 기록이 많음. ① TMAP EDC의 실제 RGData 키 목록(`firstTBTInfo`, `limitSpeed`, `showSDI`, `speedInKmPerHour`, `currentRoadName`, 차로 등) ② **카카오내비 앱 알림엔 회전 정보 없음** (폰 단독·AA 둘 다, 카카오내비 4.52.0) ③ 카카오내비의 AA 안내는 **차량 계기판 채널로만 감**(DHU 계기판에서 확인) ④ AA 차량 화면은 앱별 가상 디스플레이라 **접근성 서비스로 못 읽음** ⑤ TMAP EDC 무료 요금제는 하루 1건이라 사실상 쓸 수 없고 Premium 필요(1건당 110원, 2026-11 기준) ⑥ KNRGCode → TMAP 회전코드 대응표. | **LICENSE 없음** → 코드 복사 불가, 실측 정보·설계 참고 | **매우 높음 (정보원)** |
| **[Rusiperso/TmapNda](https://github.com/Rusiperso/TmapNda)** ✅ | 티맵·카카오·네이버 안내를 openpilot(comma)에 UDP로 보내는 앱. `com.tmapmobility.tmap:tmap-ui-sdk:1.0.0.0163` 사용. README상 **TMAP 키를 무료 요금제로 발급**해 씀. 제한속도·SDI·회전 처리 코드가 많음. | LICENSE 없음 | 높음 (정보원). TMAP UI SDK가 무료로 실사용 중이라는 근거 |
| **[TmapSDK/TmapUI_FlutterSDK](https://github.com/TmapSDK/TmapUI_FlutterSDK)** ✅ (공식, v1.0.59) | TMAP UI SDK 공식 Flutter 플러그인. `DriveGuide` 스트림 필드: `speed_in_kmh`, `limit_speed`, `current_road_name`, `first/second_tbt_info`(`tbt_distance`, `tbt_turn_type`, `road_name`, `near/mid/far_direction_name`, `cross_name`), `first/second_sdi_info`(`sdi_type`, `sdi_distance`, `sdi_speedlimit`, 구간단속 평균속도 등), `lane_info`, 남은 거리·시간. SDI 종류에 `schoolZoneStart/End`, `elderStart/End`, 각종 단속카메라 포함. 의존성 저장소 `devrepo.tmapadmin.com`, minSdk 24. | 저장소에 LICENSE 없음. SDK 사용은 TMAP 이용약관 | **매우 높음** — 프로토타입 어댑터가 이 키 이름을 그대로 씀 |
| [Kakao Mobility KNSDK](https://developers.kakaomobility.com/reference/android-ui-ref-kotlin/class-KNSDK.html) 🔶 | 공식 레퍼런스에 `KNGuidance_GuideStateDelegate`, `KNGuidance_RouteGuideDelegate`, `KNGuidance_SafetyGuideDelegate` 등 존재. 데브톡에서 `didUpdateSafetyGuide`로 카메라·방지턱 수신 사례. DayzHUD: 개인·비상업 무료, 실시간 길안내 하루 100,000건(데브톡 답변 인용) | 카카오 약관 | 높음 |
| **[opencardev/aasdk](https://github.com/opencardev/aasdk)** ✅ | Android Auto 프로토콜 C++ 구현. `navigationstatus` 서비스 정의: `INSTRUMENT_CLUSTER_START/STOP/NAVIGATION_STATE/CURRENT_POSITION`, `NavigationManeuver`(42종), `NavigationLane`, 거리·도로·목적지. **제한속도·카메라 필드 없음.** | GPL-3.0 | 중간 (AA 경로) |
| **[andreknieriem/headunit-revived](https://github.com/andreknieriem/headunit-revived)** ✅ | 안드로이드 기기를 AA 수신기로 만드는 앱. 폰의 AA 계기판 안내를 **브로드캐스트로 재송신**: `com.andrerinas.headunitrevived.NAVIGATION_UPDATE` (extras `distance_meters`, `road`, `next_event_type`, `turn_side`, `turn_number`, `total_distance_meters` 등). | **AGPL-3.0** (앱 그대로 쓰고 브로드캐스트만 받으면 브리지 앱에 전염 없음) | 높음 (AA 경로 핵심 부품) |
| [mossyhub/openautolink](https://github.com/mossyhub/openautolink) ✅ | GM AAOS 헤드유닛용 AA/CarPlay. 계기판·HUD 연동. aasdk 포크에 내비 확장. | GPL-3.0 | 참고 (GM 전용) |
| [fifthBro/mh2p-cluster](https://github.com/fifthBro/mh2p-cluster) ✅ | 포르쉐 PCM5/MH2P에서 AA·CarPlay 안내를 디지털 계기판에 띄움. 아우디는 실험적이며 "**HUD에는 화살표가 안 뜸(도로명만)**"이라고 명시. | CC BY-NC-SA 4.0 | 참고. 순정 헤드유닛에 코드를 올리는 방식이라 이 과제의 '순정 펌웨어 불변' 원칙과 맞지 않음 |
| [kkrvch/mib-std2-kombibridge](https://github.com/kkrvch/mib-std2-kombibridge) ✅ | VW MIB2 STD2에서 AA 안내를 계기판 BAP로 넣음. "재플래시 없이, 되돌릴 수 있게". | LICENSE 없음 | 참고 (다른 제조사의 같은 문제 해결 사례) |
| [rnd-ash/W203-canbus](https://github.com/rnd-ash/W203-canbus) ✅, [MBUX-Port](https://github.com/rnd-ash/MBUX-Port) ✅ | 구형 벤츠(W203/W211/W209)에서 Arduino와 CAN 실드 2개로 계기판에 문자 표시. CAN-B 83.3 kbps 주의점, 로그 재생기(Replayer), XSMonitor DAT 변환기. | W203-canbus: MIT / MBUX-Port: LICENSE 없음(보관됨) | 중간. 방법론 참고. W222와 버스 구조가 다름 |
| [dspl1236/MMI3G-Toolkit PR #24](https://github.com/dspl1236/MMI3G-Toolkit/pull/24) 🔶 | 아우디 MMI3G → 계기판 화살표, TP2.0 채널 | — | 참고 |
| 인프라텍 × TMAP EDC HUD 🔶 ([EBN 2023](https://www.ebn.co.kr/news/view/1589412)) | TMAP EDC SDK 기반 사제 HUD, 블루투스 + 'TMAP 플러스허드' 앱 자동 연동 | 상용 | 대안 (순정 HUD 아님) |
| 부산 '굿사운드' W222 S500 전기형 "티맵 연동 HUD" 🔶 ([오카](https://m.oh-car.co.kr/goods/goods_view.php?goodsNo=1000090205), [YouTube](https://www.youtube.com/watch?v=IotxAHMhuTA)) | 무선 AA 모듈 장착 사례. 실제 순정 HUD에 화살표가 뜨는지, 어떤 방식인지는 공개 자료로 확인 불가. 클리앙 후기는 "**전기형은 무선 모듈로 전체화면은 되지만 HUD 연동은 안 됨, 후기형(NTG5.5 순정 AA)에서 가능**" 🔶 | 상용 | 반드시 직접 문의할 것 (12장) |

### 1.3 찾지 못한 것 (부재 확인)

- W222/W205/W213 **계기판 길안내 CAN 메시지 ID·형식을 공개한 자료**: GitHub 코드 검색, MBWorld, MHH Auto, 중국 커뮤니티(汽车之家) 모두 없음. MBWorld에 2016 W222 CAN 해킹 자료를 묻는 글은 있으나 답이 없음 🔶.
- **W222용 중국 안드로이드 화면이 '원차 계기판/HUD에 안드로이드 내비 표시'를 지원한다는 자료**: 없음. 중국 검색 결과는 중앙 화면 교체와 CarPlay 위주였다.
- 독일어 커뮤니티(motor-talk 등)와 XDA는 네트워크 차단으로 직접 검색하지 못했다. 검색 엔진 결과에도 해당 주제 글은 나오지 않았다.

---

## 2. W222 HUD 데이터 경로

```
                        (CAN-HMI / CAN-A 중 어디인지 ❓)
 [COMAND NTG5 헤드유닛] ───── 길안내 데이터(화살표·거리·도로명) ─────▶ [계기판 IC]
        │ LVDS (영상)                                                    │  HUD 영상 계산
        ▼                                                                │  HSVL(고속 영상 링크)
 [중앙 디스플레이] ◀── 사제 올인원이 보통 여기에 끼어듦                    ▼  + CAN-HMI(제어)
                                                                      [HUD]
 [ADAS·차체 ECU] ── FlexRay/CAN ── 게이트웨이 ── CAN-HMI ──▶ [계기판 IC] (경고·속도·ACC 등)
```

| 구성 | 역할 | 근거 |
|---|---|---|
| 계기판(IC) | **HUD 영상을 직접 계산**해 HSVL로 HUD에 보냄. HUD는 계기판에 있는 정보만 표시 가능 | 🔶 StarTuned "Eyes Forward" ("instrument cluster control unit calculates the image… sends it over a High-Speed Video Link (HSVL)", "HUD can display only information that is also available on the instrument cluster") |
| CAN-HMI | 계기판↔HUD 제어, 조향 스위치 신호 등이 FlexRay → 점화 잠금(N73) → CAN-HMI로 계기판에 도착 | 🔶 같은 자료 |
| HUD 배선 | 전원·접지·CAN·LVDS 묶음 케이블(부품번호 2225408808로 언급) | 🔶 [MBWorld HUD 레트로핏](https://mbworld.org/forums/w222-s-2014-2020-s-300-s450-d-e-500-550-e-560-600-maybach-s-400-500-600/894862-retrofit-hud.html) |
| 계기판·헤드유닛 연결 | 계기판·디스플레이·헤드유닛 사이에 **HMI 버스와 CAN A**가 지나감 | 🔶 [W222 IC 레트로핏 어댑터 설명서](https://www.bmwcustomretrofit.com/Manuals/Extended_MB_W222_IC_Retrofit_Adapter_Instruction.pdf) |
| COMAND | 길안내 엔진. 계기판에 안내 데이터 송신 | 🔶 (계기판 표시가 COMAND 내비 장착 여부에 따라 달라진다는 서술) |
| 사제 올인원 | 보통 COMAND↔중앙 디스플레이 LVDS를 가로채 화면을 전환함. CAN 디코더로 키·후진 신호를 읽음 | 🔶 일반 구조. **이 차량의 실제 연결점은 ❓** |
| OBD 단자 | 진단 CAN만 노출 (게이트웨이 뒤). CAN-HMI 트래픽은 보이지 않을 가능성 큼 | ❓ 실측 필요 |

**결론**

- HUD 영상선(HSVL)에 직접 영상을 넣는 방식은 제외한다. 링크 규격이 비공개이고, 넣는 순간 계기판이 그리는 ADAS·경고 표시를 덮어 버린다.
- 올인원의 LVDS는 중앙 화면용이다. HUD와는 상관없다.
- 남는 방법은 **계기판이 받는 길안내 메시지를 계기판에 공급하는 것**뿐이다. 계기판이 자기 아이콘 세트로 그리므로, 표현할 수 있는 화살표 종류·글자 길이·한글 지원은 **계기판 펌웨어가 정한다** ❓.

**아직 모르는 것 (실측 대상)**: 길안내 메시지가 지나가는 버스(CAN-HMI인지 CAN-A인지, MOST인지), ID, 단일 프레임인지 분할 전송(ISO-TP류)인지, 카운터·체크섬 유무, 계기판이 송신자 상태(COMAND 생존 신호)를 확인하는지, 한글 도로명 인코딩, 표시 가능한 화살표 종류, 한국형 COMAND가 카메라·어린이보호구역을 계기판에 보냈는지.

---

## 3. 추가 하드웨어 없이 가능한가

| 방법 | 판단 | 근거 |
|---|---|---|
| A. 순정 Smartphone Integration(14U) 활성화 → 폰 티맵을 AA로 → 계기판·HUD | **가능성 낮음, 확인 비용은 작음** | 🔶 14U 레트로핏은 NTG5*1 COMAND Online, 2015-11-30까지 생산분 대상. "W222 NTG5.2는 불가"라는 포럼 글. 2017 GLA 소유자: 계기판 안내는 순정 내비만. 클리앙: W222 **후기형(NTG5.5)** 에서는 AA → HUD 됨, 전기형은 안 됨. 단, Mercedes-Benz Korea 커넥트 스토어에 'Smartphone Integration' 상품이 있으므로 **VIN으로 구매 가능 여부만 확인**할 것 |
| B. 올인원 CAN 디코더로 계기판에 안내 송신 | **현재 불가 (근거 부재)** | 디코더 펌웨어는 비공개이고, Android↔디코더 UART 프로토콜은 제조사별로 정해져 있음. 키·후진·문·레이더 같은 정해진 항목만 다룸 🔶. W222 계기판 길안내를 지원한다는 디코더 자료 없음. 디코더가 어느 버스에 물려 있는지도 ❓ |
| C. 올인원 LVDS 출력 | **불가** | LVDS는 중앙 화면 경로. HUD 영상은 계기판이 만든다 |
| D. 올인원 블루투스·Wi-Fi로 HUD에 직접 | **불가** | 순정 HUD에는 무선 인터페이스가 없다 🔶 |

**결론: 순정 HUD에 띄우려면 현재 근거로는 추가 하드웨어가 필요하다.** 위 A·B 두 확인 항목이 '예'로 나오면 다시 판단한다.

---

## 4. 안드로이드 쪽: 티맵·카카오 데이터 획득 매트릭스

| 데이터 | TMAP UI SDK (앱 안 엔진) | TMAP EDC SDK (기존 TMAP 앱 연동) | TMAP 앱 알림 | 카카오 KNSDK (앱 안 엔진) | 카카오내비 앱 알림 | AA 수신(HUR) ← 폰 티맵/카카오 | 접근성(화면 읽기) |
|---|---|---|---|---|---|---|---|
| 회전 종류 | ✅ `tbt_turn_type` | 🔶 `firstTBTInfo` | ❓ | 🔶 `KNRGCode` | ❌ 없음 | ✅ `next_event_type`+`turn_side` | ❓ 불안정 |
| 다음 회전까지 거리 | ✅ `tbt_distance` | 🔶 | ❓ | 🔶 | ❌ | ✅ `distance_meters` | ❓ |
| 도로 제한속도 | ✅ `limit_speed` | 🔶 `limitSpeed` | ❓ | ❓ 도로 제한속도 / 🔶 카메라·구간 제한속도 | ❌ | ❌ 프로토콜에 없음 | ❓ |
| 현재 속도 | ✅ `speed_in_kmh` | 🔶 `speedInKmPerHour` | — | 🔶 `gpsMatched` | — | ❌ (폰 GPS로 대체) | — |
| 단속카메라·구간단속 | ✅ `sdi_type`, `sdi_distance`, 구간 평균속도 | 🔶 `showSDI` | ❓ | 🔶 `KNSafety_Camera/Section` | ❌ | ❌ | ❓ |
| 어린이보호구역 | ✅ `schoolZoneStart/End` | 🔶 (SDI 20) | ❓ | 🔶 `ChildrenProtectionZone` | ❌ | ❌ | ❓ |
| 도로명·방면 | ✅ `road_name`, `near_direction_name` 등 | 🔶 `currentRoadName` | ❓ | 🔶 | ❌ | ✅ `road` | ❓ |
| 차로 | ✅ `lane_info` | 🔶 | — | 🔶 `KNLane` | — | ✅ (`NavigationLane`, HUR 브로드캐스트엔 미포함) | — |
| 안내 시작·종료 | ✅ 스트림 시작·종료 | 🔶 등록·콜백 | 알림 생성·삭제 | 🔶 `guidanceGuideEnded` | 🔶 알림 | ✅ START/STOP | — |
| 비용·조건 | 🔶 무료 요금제로 발급해 사용 중(TmapNda), 상업 이용은 계약 | 🔶 **Premium 유료**(1건 110원, 2026-11) | 없음 | 🔶 개인·비상업 무료(일 10만 건) | 없음 | 무료 (AGPL 앱) | 없음 |
| 사용자 경험 | 우리 앱 안에서 TMAP 엔진으로 안내 (TMAP 앱과 별개) | **평소 쓰는 TMAP 앱 그대로** | — | 우리 앱 안에서 카카오 엔진으로 안내 | — | 폰 필요 | — |

메모
- TMAP UI SDK의 `sdi_type` 선언 순서는 TMAP `nSdiType` 번호와 같다(0 신호·과속, 1 과속, 2~4 구간단속, … 19 철길, 20 어린이보호구역, 22 과속방지턱). DayzHUD의 카카오→TMAP 대응표와 맞대어 교차 확인했다 ✅🔶.
- TMAP 앱 알림 내용은 공개 실측 기록을 찾지 못했다 ❓. 올인원에서 알림 덤프로 한 번 확인할 가치는 있지만 우선순위는 낮다.
- 접근성 서비스는 앱 업데이트마다 깨지기 쉽다. DayzHUD도 카카오 HUD 모드 화면 읽기를 만들었다가 SDK로 바꾸며 지웠다 🔶. **최후 수단으로만** 둔다.
- 올인원 Android 버전이 낮으면 SDK 최소 버전(TMAP UI SDK: API 24)과 백그라운드 제한을 확인해야 한다.

**권장 순서**: ① TMAP EDC(기존 TMAP 앱을 그대로 쓰고 싶을 때, 유료) 또는 TMAP UI SDK(무료, 안내 화면이 우리 앱) → ② 카카오 KNSDK → ③ AA 수신(폰 사용 시 보조).

---

## 5. GAIA2 구조 분석

확인된 사실 (모두 🔶)
- 순정 HUD 장착 벤츠 C·E·S·CLS·GLC 대상. **아틀란 3D 지도 전용**("This HUD interface works with ATLAN 3D map only"). 짝이 되는 셋톱은 M2C-200IW(안드로이드).
- 벤츠 설치는 **계기판을 떼고 계기판 뒤에서 POWER/CAN 배선**을 함. "플러그앤플레이, 차량 CAN 배선 손상 없음"(W205·GLC 시공기). 즉 계기판 가까운 CAN에 붙는다.
- BMW용 GAIA 패키지 구성은 HUD 인터페이스, Power/CAN 케이블, **UART 케이블**, LVDS 케이블. BMW 시공기 원문: "N-LINK2 안의 지도 안내 정보를 모아 HUD에 표시". → **셋톱 → UART → GAIA → 차량 CAN** 구조로 보인다(벤츠용도 같은지 ❓).
- 단종. 펌웨어 2021-11-15.

추정 구조
```
[M2C-200IW: 아틀란 앱 → (내부 서비스) → UART] ──▶ [GAIA2: 프로토콜 변환] ──CAN(계기판 뒤)──▶ [IC] ──HSVL──▶ [HUD]
```

**M2C 없이 독립 안드로이드 앱과 연결하는 방법**

| 방법 | 가능성 | 비고 |
|---|---|---|
| 판매사(인디웍)에 UART 프로토콜·SDK 요청 | ❓ 문의 필요 | 단종 제품이라 기술 공개 협조를 기대할 여지가 있다. **가장 먼저 할 일** |
| M2C↔GAIA2 UART를 수동 관측해 형식 파악 (본인 소유 장비, 상호운용 목적) | 기술적으로 가능 | M2C와 GAIA2를 둘 다 구해야 한다. 아틀란 앱이 내는 값 범위만큼만 재현 가능 |
| GAIA2의 CAN 출력을 로깅해 W222 길안내 메시지를 알아내기 | 기술적으로 가능 | **W222 메시지 형식을 얻는 지름길**. GAIA2가 이미 실차에서 쓰는 메시지이므로 6장 Phase 2의 큰 부분이 해결된다 |
| GAIA2를 그대로 쓰고 올인원에서 M2C를 흉내 | 위 UART 형식을 알아야 함 | GAIA2의 안전 동작(경고 미표시 원인)이 해명되지 않으면 실차 적용 대상에서 제외 |

**"전기형에서 일부 안전 경고 미표시" 문제**: 원인을 설명한 공개 자료가 없다 ❓. 짐작은 두 가지다. GAIA2가 계기판 쪽 메시지를 가로채면서 일부를 놓치는 경우, 또는 전기형 계기판 펌웨어가 다른 경우. 이 원칙상 **원인을 모르는 채로 GAIA2를 실차에 쓰지 않는다.** 1번 문의 때 함께 물어볼 것.

---

## 6. Android Auto 계기판 안내 재활용

| 경로 | 판단 |
|---|---|
| 순정 NTG5(전기형)의 AA → 계기판·HUD | 🔶 전기형에선 안 된다는 후기. 3장 A 확인만 |
| **올인원에서 AA 수신기(Headunit Revived) 실행 → 폰 티맵·카카오 AA 안내 → 브로드캐스트 → 브리지 앱** | ✅ 소프트웨어 경로는 확인됨. 폰 AA 앱이 '계기판 안내'를 보내야 하는데, **카카오내비는 보냄 🔶 (DayzHUD DHU 실측)**, **티맵은 ❓**(BMW·W222 후기형에서 HUD 표시 후기가 있어 보낼 가능성 높음 🔶). 단 제한속도·카메라는 이 채널에 없다 |
| 올인원 기본 탑재 AA 수신기(ZLink 등)에서 안내 꺼내기 | ❓ 비공개 앱. 기대하지 않음 |
| 우리 앱을 AA 내비 앱으로 만들기 | 해당 없음 (차량이 AA 헤드유닛이 아님). 참고: AA 17.7+는 사이드로드 내비 앱을 차량 목록에서 숨김 🔶 |

AA 경로는 '폰을 쓰는 날의 보조 입력'으로만 둔다. 주 입력은 올인원 안의 SDK다.

---

## 7. 추가 하드웨어 선택지 비교

비용은 2026-11 국내 일반 쇼핑몰·해외 직구 대략 시세다. 구매 전 확인할 것.

| 안 | 구성 | 순정 HUD 표시 | 난이도 | 비용(대략) | 위험 | 판단 |
|---|---|---|---|---|---|---|
| H0 사제 HUD 별도 장착 | Kivic·인프라텍(TMAP EDC) 등 | ❌ (별도 장치) | 낮음 | 10~30만 원 | 낮음 | 목표와 다름. 차선책 |
| H1 GAIA2 + M2C 그대로 | 판매사 구성 | ✅ 아틀란만 | 낮음 | 중고 구매 시 ❓ (단종) | 전기형 경고 미표시 | 목표와 다름 (티맵 아님) |
| H2 GAIA2 + M2C 흉내 | GAIA2 + USB-UART(올인원) | ✅ 가능성 | 중간 | GAIA2 중고 ❓ + 1만 원 | 프로토콜 미상, 경고 문제 | 판매사가 협조하면 1순위 |
| **H3 ESP32 듀얼 CAN 게이트웨이** | ESP32-S3(TWAI) + MCP2515(SPI CAN) + 트랜시버 2개 + 직결 릴레이 + 12→5V 차량용 강압 + 하네스 | ✅ 목표 | 높음 (메시지 해석이 핵심) | 부품 5~10만 원 + 커넥터·하네스 3~5만 원 | 메시지 미상, 지연·오류 시 표시 문제 | **권장** |
| H4 STM32 듀얼 CAN 보드 | Macchina M2, Longan CANBed Dual 등 기성 보드 | ✅ 목표 | 높음 | 5~15만 원 | H3과 같음 | H3 대안 (기성품이라 신뢰성 좋음) |
| H5 Raspberry Pi + 2채널 CAN HAT | Pi 4/5 + Waveshare 2-CH CAN HAT + 전원관리 | ✅ 목표 | 높음 | 15~25만 원 | 부팅 시간·SD카드 손상·전원 차단 처리 | 관측·벤치용으로는 좋음, 실차 상시 게이트웨이로는 비권장 |
| H6 HUD 영상(HSVL) 주입 | 직렬화 칩 역분석 | — | 매우 높음 | — | ADAS 표시 가림 | **제외** |

공통 관측·시험 장비
- USB-CAN 어댑터(listen-only 지원: CANable 2.0 / PCAN-USB 등) 5~40만 원
- 중고 W222 계기판(가능하면 같은 부품번호) + 벤치 전원 12 V 정전압 전원 + 커넥터: 계기판 중고가 ❓(편차 큼), 전원 5~10만 원
- 배선도 열람(WIS/Xentry 접근 또는 정비소 협조) ❓

H3 게이트웨이 필수 설계 요소
1. **직결 릴레이**(전원이 없으면 COMAND↔계기판이 전선으로 바로 이어지는 '평상시 닫힘' 구성): 게이트웨이 고장·전원 차단 시 순정 상태.
2. 하드웨어 감시 타이머: MCU가 멈추면 릴레이 해제.
3. 기본은 **바이트 그대로 전달**. 바꾸는 대상은 **검증된 길안내 메시지 화이트리스트**뿐.
4. 순정 내비 안내 감지 시(COMAND가 안내 중 상태를 보내면) 삽입 중지.
5. 안드로이드 하트비트 1초 끊기면 삽입 중지. 안내 데이터 TTL 2초.
6. 전달 지연 측정(목표: 프레임당 1 ms 미만)과 버스 부하 측정.

---

## 8. 필요한 차량·올인원 정보 목록

### 차량
1. VIN과 **데이터카드(SA 코드 목록)**: HUD 코드, COMAND 종류, 14U 유무, 국가 사양. 정비소나 VIN 조회로 확보
2. COMAND 부품번호·소프트웨어 버전(NTG5*1인지 *2인지), 지도 버전
3. 계기판·HUD 부품번호와 소프트웨어 버전
4. **순정 내비 안내 중 HUD·계기판 사진·동영상**: 화살표 종류, 거리 막대, 도로명 길이, 한글 표시, 차로 추천, 카메라 경고 표시 여부
5. 순정 내비로 보여줄 수 없는 항목 목록 (이번 목표 중 무엇이 계기판 아이콘에 없는지)
6. 배선도(WIS): COMAND·계기판 커넥터의 CAN-HMI·CAN-A 핀, 종단 저항 위치, CAN 분배기 위치
7. 현재 장착된 ADAS 옵션(디스트로닉, 교통표지 인식·속도제한 보조 등): 건드리면 안 되는 메시지의 범위를 정할 때 필요
8. Mercedes-Benz Korea 커넥트 스토어에서 'Smartphone Integration' 구매 가능 여부 (VIN 입력)

### 올인원
1. 제조사·모델명, 판매·시공점, 영수증상 품명
2. Android 버전, SoC, RAM, 루팅 가능 여부, 시스템 앱 설치 가능 여부
3. **MCU 펌웨어 버전**, **CAN 디코더 제조사·모델·펌웨어**(Raise / Hiworld / XinPu / Simple Soft / Binary 등), 설정 메뉴의 'CAN 프로토콜/차종' 항목 캡처
4. 디코더가 물린 위치(어느 커넥터, 어느 버스), LVDS 연결 방식(사진)
5. USB 호스트 포트 수, USB-시리얼 드라이버(CH340/CP210x/FTDI) 지원 여부, 블루투스·Wi-Fi 사양
6. 백그라운드 앱 강제 종료 정책(중국 펌웨어의 '앱 화이트리스트' 메뉴), 시동 시 자동 실행 설정
7. 설치된 TMAP·카카오내비 버전, GPS 소스(내장 GPS인지 차량인지)
8. 내장 AA/CarPlay 수신 앱 이름
9. 제조사·시공점에 물어볼 질문: "디코더에서 계기판(仪表) 내비 정보 표시 기능이 있는가, 디코더 UART 프로토콜 문서를 받을 수 있는가"

### 계정
- SK open API(TMAP) 앱 키 / 카카오 디벨로퍼스 네이티브 앱 키 / (선택) 인디웍 기술 문의 답변

---

## 9. 권장 시스템 아키텍처

```
┌──────────────────────── 안드로이드 올인원 ────────────────────────┐
│ [TMAP UI SDK 또는 TMAP EDC ← TMAP 앱]  [카카오 KNSDK]  [Headunit Revived ← 폰 AA] │
│                │                        │                 │ (NAVIGATION_UPDATE 브로드캐스트) │
│                └──────────┬─────────────┴─────────────────┘                     │
│                    [NavBridge 앱 (Foreground Service)]                           │
│                     · 공통 NavState로 변환                                         │
│                     · 안전 규칙(HudArbiter): TTL, 순정 우선, 카메라는 글자로만     │
│                     · 하트비트 500 ms                                              │
└────────────────────────────┬────────────────────────────────────┘
                             │ USB-시리얼 (권장) / BLE
                ┌────────────▼─────────────┐
 [COMAND] ─CAN─▶│ 게이트웨이 (ESP32/STM32)  │─CAN─▶ [계기판 IC] ─HSVL─▶ [HUD]
                │ · 기본: 바이트 그대로 전달 │
                │ · 화이트리스트 메시지만 교체│
                │ · 하트비트 끊김 → 교체 중지 │
                │ · 고장·무전원 → 릴레이 직결 │
                └───────────────────────────┘
```

설계 규칙
- **송신 범위 최소화**: 게이트웨이는 COMAND 출력 중 길안내 메시지만 바꾼다. 다른 ECU의 메시지(ADAS·경고·속도)는 경로상 손대지 않는다. 화이트리스트는 벤치에서 검증한 ID만 넣는다.
- **순정 우선**: 순정 내비가 안내를 시작하면 즉시 손을 뗀다.
- **안전 정보는 글자로**: 카메라·어린이보호구역·구간단속은 계기판이 도로명 칸에 표시하는 문자열로만 보여준다. 이 칸이 임의 한글 문자열을 받는지는 ❓이며 벤치에서 확인한다. 차량 제한속도 신호는 만들지 않는다.
- **안드로이드 쪽 판단과 게이트웨이 쪽 판단을 이중화**: 앱이 '보여도 된다'고 해도 게이트웨이가 하트비트·순정 안내 상태를 스스로 확인한다.
- **로그**: 게이트웨이 상태 변화와 교체한 프레임 수를 기록해 사후 검증할 수 있게 한다.

---

## 10. 단계별 개발·검증 계획

| 단계 | 내용 | 차량 접촉 | 완료 기준 (다음 단계 진입 조건) |
|---|---|---|---|
| **P0 정보 수집** | 8장 목록 확보. 인디웍·시공점·올인원 판매사 문의. MB 커넥트 스토어 14U 확인 | 없음 | 차량·올인원 사양표 완성. 3장 A·B 확인 결과 |
| **P1 데이터 소스** | 올인원에 TMAP UI SDK(또는 EDC)·KNSDK·Headunit Revived 설치. NavBridge 앱으로 NavState 로그 기록. 이 저장소의 `scenario` 형식으로 저장해 PC에서 재생 | 없음 (주행은 하되 차량 배선 없음) | 30분 주행 동안 안내 끊김 없음. 화면 안내와 로그 값 일치율 확인. 백그라운드·재부팅 후 자동 시작 |
| **P2 수동 관측** | USB-CAN을 **listen-only**(가능하면 TX 핀 물리 차단)로 COMAND 또는 계기판 커넥터 쪽 CAN-HMI·CAN-A에 연결. 순정 내비 '안내 없음'·'안내 중' 구간을 나눠 기록. `w222hud.canlog`로 후보 ID를 좁힘. GAIA2를 구하면 그 출력도 기록 | 배선 탭만 (송신 없음) | 길안내 후보 메시지 표: 버스·ID·주기·바이트 의미 가설 |
| **P3 벤치 시험** | 중고 W222 계기판(+HUD)을 책상에서 전원 연결. P2 로그를 그대로 재생해 계기판이 화살표를 그리는지 확인 → 바이트를 바꿔 의미 확정. 카운터·체크섬·생존 신호 조건 확인. 한글 도로명 길이·인코딩 확인 | 없음 (독립 시험 환경) | 화살표 종류별·거리·도로명 매핑표 완성. 계기판 고장코드 없음 |
| **P4 HIL** | 게이트웨이를 '녹화 재생기 ↔ 게이트웨이 ↔ 벤치 계기판' 사이에 넣고 시험. 전원 차단, MCU 리셋, USB 분리, 앱 강제 종료, 순정 안내 시작 같은 고장을 주입 | 없음 | 모든 고장에서 순정 표시로 복귀. 화이트리스트 밖 프레임 바이트 동일. 지연 측정값 |
| **P5 실차 정차 시험** | 시동 ON·엔진 OFF·정차. 게이트웨이 PASSTHROUGH 상태에서 '직결'과 '게이트웨이 통과'의 전체 CAN 로그를 비교(화이트리스트 밖 바이트 동일) → 그다음 삽입 시험 | 있음 | 고장코드 없음, ADAS·경고 표시 정상, 순정 내비와 전환 정상 |
| **P6 저속·도로 시험** | 폐쇄 구역 저속 → 일반 도로. 경고등·ACC·차선 경고 표시를 매번 점검 | 있음 | 1,000 km 무사고·무고장코드 |

각 단계는 이전 단계 완료 기준을 통과해야 시작한다. P3 이전에는 실차 버스에 아무것도 보내지 않는다.

---

## 11. 실차 연결 없이 검증하는 최소 기능 프로토타입 (이 저장소)

`prototype/` 폴더. Python 3.10+, 외부 의존성 없음(PNG 출력만 Pillow).

| 모듈 | 하는 일 | 검증 |
|---|---|---|
| `w222hud/navstate.py` | 앱에 상관없는 공통 안내 모델(회전·거리·도로명·방면·제한속도·안전 정보) | — |
| `adapters/tmap_uisdk.py` | **공식 TMAP UI SDK DriveGuide JSON 키**를 그대로 읽어 NavState로 변환. SDI(카메라·어린이보호구역·구간단속) 포함 | 단위 시험 |
| `adapters/kakao_knsdk.py` | KNSDK 안내값(브리지가 보낼 JSON) 변환. KNRGCode 대응은 DayzHUD 실측표 | 단위 시험 |
| `adapters/aa_hur.py` | Headunit Revived `NAVIGATION_UPDATE` extras 변환 | 단위 시험 |
| `policy.py` | 안전 규칙: TTL 2초, 순정 우선, 미검증 매핑은 시뮬레이션 전용, 카메라는 글자로만, **제한속도 신호 삽입 금지 상수** | 단위 시험 |
| `gateway_sim.py` | 게이트웨이 상태 기계(BYPASS/PASSTHROUGH/INJECT). 프레임 ID는 기호로만 다루며 실제 숫자 없음 | 안전 불변식 시험 |
| `scenario.py` | 앱 데이터 + 고장(앱 멈춤, 링크 끊김, 순정 안내 시작, MCU 고장)을 시간순으로 재생. HUD 모형(PNG·글자) 출력. 불변식 위반 시 종료 코드 1 | 시나리오 3종 |
| `canlog.py` | candump 로그 두 개(순정 안내 없음/있음)를 비교해 길안내 후보 메시지를 점수화. **송신 기능 없음** | 가상 로그 시험 |

실행
```bash
cd prototype
python3 -m pytest -q                                   # 22개 시험
python3 -m w222hud.scenario scenarios/tmap_city.jsonl --mapping-verified --png out/
python3 -m w222hud.scenario scenarios/aa_kakao.jsonl --ascii
python3 -m w222hud.canlog samples/synthetic_baseline.log samples/synthetic_guidance.log
```

`tmap_city` 시나리오 결과(HUD 모형): 우회전과 과속카메라, 좌회전과 어린이보호구역, 순정 안내 시작으로 손 뗌, 고속도로 진출과 구간단속, 링크 끊김·앱 멈춤으로 순정 복귀, MCU 고장으로 직결.

![HUD 모형](images/hud_mock_tmap_city.png)

주의
- 시나리오와 CAN 로그는 **가상**이다. 가상 로그의 ID(0x7A0~0x7A5)는 일부러 지어낸 값이며 W222 메시지가 아니다.
- HUD 모형은 결정 결과를 보는 그림일 뿐이다. 실제 계기판 아이콘이 아니다.
- 안드로이드 NavBridge 앱은 아직 만들지 않았다. P1에서 DayzHUD·TmapNda의 공개 설계를 참고해 새로 작성한다(두 저장소 모두 라이선스가 없어 코드를 복사하지 않는다).

---

## 12. 위험·막힌 곳과 대체 경로

| 위험 | 영향 | 대체 경로 |
|---|---|---|
| W222 길안내 CAN 메시지가 공개돼 있지 않음 | 핵심. 해결 못 하면 순정 HUD 표시 불가 | ① 인디웍 협조 ② GAIA2 출력 로깅 ③ 순정 내비 안내 로그 + 벤치 재생 ④ 굿사운드 등 시공점의 W222 전기형 사례 방식 문의 |
| 계기판이 송신자 인증·카운터·체크섬을 요구 | 삽입 난이도 상승 | 게이트웨이 방식이면 COMAND 원본 프레임의 카운터를 이어받아 계산 가능(벤치에서 확인) |
| 길안내 메시지가 MOST 등 CAN 아닌 버스 | ESP32 방식 불가 | P2에서 CAN에 안 보이면 즉시 판단. 그 경우 H2(GAIA2) 외 경로는 사실상 막힘 |
| 계기판이 한글 임의 문자열을 표시하지 못함 | 카메라·어린이보호구역 글자 표시 불가 | 화살표·거리만 HUD, 안전 정보는 올인원 화면·음성 |
| 순정 HUD 아이콘 세트에 없는 안내(예: P턴, 하이패스 차로) | 일부 안내 단순화 | 가까운 화살표로 대응 (어댑터 표에 반영) |
| TMAP EDC 유료, 약관 | 비용 | TMAP UI SDK(무료 요금제 사용 사례) 또는 KNSDK |
| 올인원 백그라운드 강제 종료 | 안내 끊김 | Foreground Service, 제조사 화이트리스트, 게이트웨이 TTL로 안전하게 복귀 |
| 법·보증 | 차량 개조, 소프트웨어 약관 | 순정 펌웨어 미변경, 탈착 가능한 게이트웨이, 비상업 개인 사용 |

---

## 13. 출처

GitHub (직접 내려받아 확인)
- https://github.com/vuvvvv/MapSniff
- https://github.com/CitizenOneX/gmaps_nav_hud_frame
- https://github.com/endofday-hub/DayzHUD
- https://github.com/Rusiperso/TmapNda
- https://github.com/TmapSDK/TmapUI_FlutterSDK
- https://github.com/opencardev/aasdk
- https://github.com/andreknieriem/headunit-revived
- https://github.com/mossyhub/openautolink
- https://github.com/fifthBro/mh2p-cluster
- https://github.com/kkrvch/mib-std2-kombibridge
- https://github.com/rnd-ash/W203-canbus
- https://github.com/rnd-ash/MBUX-Port

웹 (검색 색인 요약, 🔶)
- 인디웍 GAIA2 제품 페이지: https://indiwork.co.kr/shop/all-interface/hud-interface/hud-gaia2-head-up-display-for-mercedes-benz/
- 인디웍 HUD 매뉴얼 다운로드: https://indiwork.co.kr/hud-manual-download/
- 인디웍 BMW GAIA HUD: https://indiwork.co.kr/shop/all-interface/hud-interface/gaia-hud-iw04b/
- 인디웍 GLC350 시공기: https://indiwork.co.kr/simple-installation-review/mercedes-benz/163_benz_glc350_nlink2_gaia_hud/
- 인디웍 W205 시공기: https://indiwork.co.kr/simple-installation-review/mercedes-benz/67_benz_c_gps_hud_touch_aux/
- 인디웍 BMW 740Li 블로그: https://indiworkshop.blogspot.com/2018/05/bmw-740linbt-n-link2-gps-box-gaia.html
- Mercedes-Benz HUD "Eyes Forward": https://automotivetechinfo.com/2020/08/mercedes-benz-head-up-display-eyes-forward/ , PDF: https://automotivetechinfo.com/wp-content/uploads/2020/08/Eyes-Forward-Mercedes-Benz-Head-up-Display.pdf
- MBWorld W222 HUD 레트로핏: https://mbworld.org/forums/w222-s-2014-2020-s-300-s450-d-e-500-550-e-560-600-maybach-s-400-500-600/894862-retrofit-hud.html
- W222 IC 레트로핏 어댑터: https://www.bmwcustomretrofit.com/Manuals/Extended_MB_W222_IC_Retrofit_Adapter_Instruction.pdf
- MHH Auto W222 HUD 코딩: https://mhhauto.com/Thread-W222-HUD-Possible-to-Code?page=2
- GLA 계기판 AA 안내 후기: https://www.glaowners.com/threads/google-maps-display-in-instrument-cluster.27840/
- MB 14U 레트로핏 관련 MBWorld 첨부 PDF(검색 요약이 어느 파일에서 왔는지는 미확정): https://mbworld.org/forums/attachments/c-class-w205/352926d1492486803-carplay-car-play.pdf , https://mbworld.org/forums/attachments/cls-coupe-c218/417445d1533407462-cls-wit-carplay-android-auto-car-play.pdf
- MB Korea Smartphone Integration: https://shop.mercedes-benz.com/en-kr/connect/pdp/smartphone-integration/602
- MBWorld W222 CarPlay 레트로핏: https://mbworld.org/forums/s-class-w222/827548-carplay-retrofit-pre-2018-a.html
- 클리앙 "티맵과 순정 HUD 연동": https://www.clien.net/service/board/cm_car/17833589
- 클리앙 W222 S400d 후기: https://www.clien.net/service/board/cm_car/18067589
- 오카 굿사운드 W222 전기형 티맵 HUD: https://m.oh-car.co.kr/goods/goods_view.php?goodsNo=1000090205
- YouTube W222 전기형 AA HUD: https://www.youtube.com/watch?v=IotxAHMhuTA
- 카카오 KNSDK 레퍼런스: https://developers.kakaomobility.com/reference/android-ui-ref-kotlin/class-KNSDK.html , 시작 가이드: https://developers.kakaomobility.com/en/guide/android/start.html
- 카카오 데브톡 KNSDK: https://devtalk.kakao.com/t/knsdk-ios-c-its-spat/151296
- TMAP API·SDK 안내: https://www.tmapmobility.com/service/corporate/api
- TMAP EDC × 인프라텍 HUD: https://www.ebn.co.kr/news/view/1589412
- MMI3G 계기판 화살표 연구: https://github.com/dspl1236/MMI3G-Toolkit/pull/24
- MBWorld W221 CAN 토폴로지: https://mbworld.org/forums/s-class-w221/795905-w221-can-bus-thread.html
- Hackster rnd-ash 기사: https://www.hackster.io/news/integrating-an-android-infotainment-head-unit-with-a-mercedes-can-bus-649980300f84
