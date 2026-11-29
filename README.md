# W222 순정 HUD × 안드로이드 올인원 연동 연구

2016 W222 S350d(전기형, 순정 HUD)에서 안드로이드 올인원의 티맵·카카오내비 길안내를 순정 HUD에 띄울 수 있는지 조사한 결과와, 실차 없이 돌려 볼 수 있는 프로토타입입니다.

- **보고서**: [docs/REPORT.md](docs/REPORT.md) — 선행 기술·소스 검증, HUD 데이터 경로, 방법별 타당성, 필요한 정보 목록, 권장 구조, 단계별 계획
- **프로토타입**: [prototype/](prototype/) — 앱 안내값 정규화, 안전 규칙, 게이트웨이 상태 기계 시뮬레이션, HUD 모형, CAN 로그 오프라인 분석기

## 한 줄 결론

순정 HUD 영상은 계기판이 만들기 때문에, 계기판이 받는 길안내 메시지를 공급해야 합니다. 현재 공개 근거로는 추가 하드웨어(COMAND↔계기판 사이 CAN 게이트웨이) 없이 불가능합니다. 티맵·카카오 안내값은 공식 SDK로 확보할 수 있습니다. W222 길안내 CAN 메시지 형식은 공개된 곳이 없어 수동 관측과 벤치 시험으로 밝혀야 합니다.

## 프로토타입 실행

```bash
cd prototype
python3 -m pytest -q
python3 -m w222hud.scenario scenarios/tmap_city.jsonl --mapping-verified --png out/
python3 -m w222hud.canlog samples/synthetic_baseline.log samples/synthetic_guidance.log
```

이 코드는 어떤 CAN 장치도 열지 않고, 실제 벤츠 CAN ID도 들어 있지 않습니다.
