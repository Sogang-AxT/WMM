# WMM ESP32 3보드 연동판

기존 앱의 시각 디자인과 일주/궁합 계산은 유지했다. 원본은 `BIRTHDAY`, `TOUCH`, `DISPENSE 1` 더미만 있었으므로 USB 연결과 숫자 입력을 추가했다. 배출은 두 센서가 모이는 즉시가 아니라 폭주(frenzy) 영상 종료 시 한 번 발생하도록 변경했다. 원본 JS의 영상 경로는 ZIP 내부 실제 파일명과 일치하도록 NFC 정규화했다.

## 보드 업로드 (일반 ESP32 DevKit WROOM-32, PSRAM 미사용)
- `hardware/Player1/Player1.ino`: P1 버튼 10개 + 피에조 1개
- `hardware/Player2/Player2.ino`: P2 버튼 10개 + 피에조 1개
- `hardware/Effects/Effects.ino`: LED 150개 x2, 서보 1개, 미스트 2개
- 연출 보드 라이브러리: Adafruit NeoPixel, ESP32Servo. Arduino IDE에서 ESP32 Dev Module 선택.

P1/P2 동일 배선: 숫자 0~9 순서 GPIO 13,14,16,17,18,19,21,22,23,25. 버튼 반대편 GND. INPUT_PULLUP.
피에조 ADC GPIO34. 맨몸 피에조 디스크는 직접 연결 금지. 디스크 양단 1MΩ 병렬, 신호에서 ADC까지 10kΩ 이상 직렬, ADC 쪽에 상하 Schottky 클램프(하단 애노드 GND/캐소드 ADC, 상단 애노드 ADC/캐소드 3.3V). 실제 최대 펄스와 클램프 전류/전압을 확인하고 필요하면 직렬저항 증가 및 전용 보호회로 사용. 디스크 반대쪽 GND. 이미 보호된 센서 모듈인 경우 출력 범위와 핀 기능을 확인하고 0~3.3V 아날로그 출력만 사용. 5V 출력 금지. GPIO34에는 내부 풀업/풀다운이 없다. FSR(저항형 압력센서)이면 3.3V 분압 회로가 필요하며 피에조와 다르다.

피에조는 지속 압력이 아닌 눌렀을 때의 변화에 반응. `PIEZO_THRESHOLD=350`은 임시 12-bit ADC 값. `DEBUG_PIEZO=true`로 115200 시리얼 모니터의 100ms 최고값을 확인하여 조정하고 다시 false로. 각 플레이어 한 번의 누르기/가볍게 두드리기로 인증, 700ms 재감지 제한. 진동 교차감지 방지를 위해 센서 기구를 분리하고 실제 설치 후 감도 조정. 화면의 손가락 터치 문구는 원본 유지.

연출: GPIO25 P1 LED / GPIO26 P2 LED / GPIO27 서보(게임 및 테스트) / GPIO14 서보(개별 테스트 전용) / GPIO32,33 미스트 버튼용 스위치 신호. 300 LED 외부 정격 5V 전원(최대 백색 60mA/pixel 가정 18A), 다점 전원 주입, 적정 퓨즈/배선, 3.3V→5V 레벨 시프터, 330Ω 데이터 저항, 공통 GND. 서보는 별도 정격 전원과 공통 GND. 물/응결수와 전자부품 분리.
미스트는 USB-C 없이 CN2 5V/GND 외부 전원. K1 버튼 접점에 3.3V 호환 릴레이 COM/NO 연결(두 실제 독립 접점 확인). MOSFET은 K1이 GND로 당겨지는 회로인 경우에만 적합한 모듈로 사용. GPIO 직결 금지. 현재 코드는 HIGH 트리거로 가정; LOW 트리거이면 RELAY_ON/OFF 반전 및 부팅 시 오동작하지 않는 회로 필요. 두 미스트는 전시 시작 전에 반드시 정지 상태로 맞춘다. 토글 방식이므로 실제 ON/OFF를 읽지 않으며 전원/버튼 입력 이상이 있으면 상태가 어긋날 수 있다. 안전한 초기 테스트를 위해 ENABLE_SERVO, ENABLE_MIST 모두 false. 각각 별도 시험 후 true. 두 서보 모두 20→110도(90도 차이) 명령 후 0.5초 뒤 복귀 명령, 실제 이동 시간은 모터 속도/부하에 따라 다름. 미스트 K1 200ms 누름, 1.5초 후 다시 누름. 정상 정지 상태 전제. 미스트 정지가 보장되어야 한다면 전원 차단 장치 및 상태 피드백을 추가할 것.

## Windows 실행 (압축 해제 후 WMM-main 폴더에서 PowerShell)
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-build.txt
.\.venv\Scripts\python -m serial.tools.list_ports
.\.venv\Scripts\python app.py --p1 COM3 --p2 COM4 --fx COM5
```
COM 번호는 장치 관리자에서 실제 번호로 변경. Arduino IDE 시리얼 모니터 닫기. 보드는 WHO 요청에 ROLE P1/P2/FX 응답; 잘못 지정되면 시작 오류로 알려준다. 포트 생략 시 해당 보드 없이 키보드/마우스 테스트 가능. 인자 없이 실행하면 더미 모드. USB 재연결은 앱 재시작. 원본 EXE를 덮어쓰는 패치는 아니므로 소스에서 실행하거나 다시 빌드해야 한다. Windows pywebview와 USB 실물 테스트는 아직 미실시.

## 진행
1. 숫자 아무 버튼으로 인트로 시작 (시작 버튼 입력은 생일 숫자에 포함되지 않음).
2. 각 컨트롤러에서 YYYYMMDD 8자리 입력. 자동 확정; 잘못된 날짜는 해당 플레이어만 초기화. 화면 입력/Enter도 유지.
3. 기존 일주 결과, 도사 대사.
4. 센서 화면에서 각 피에조를 한 번 누르기. 해당 LED 150개 순차 충전. 둘 다 완충 후 350ms 암전, 무지개 랜덤 발광 시작. FX 보드의 EVENT CHARGE_FULL 수신 후 폭주 영상. FX 없으면 6.5초 대기; FX 응답이 12초 내 없으면 영상은 진행하되 보드는 완충/무지개 상태에서만 배출 허용.
5. 폭주 영상 종료 시 DISPENSE 1 한 번. 서보 + 미스트, LED 소등. 엔딩 영상 종료 3초 뒤 인트로 복귀 및 RESET.

## 통신 및 독립 테스트
115200 baud, Newline. 입력 보드에서 숫자 KEY 1 7, 피에조 TOUCH 1 출력 확인. P2는 숫자 2.
FX 시리얼 모니터로 `WHO`, `RESET`, `CHARGE 1`, `CHARGE 2`를 각각 전송. EVENT CHARGE_FULL 출력 후 `DISPENSE 1` 전송. 중복 배출 무시. RESET 후 다시 시도. LED 1 50 같은 퍼센트 수동 명령도 유지. 미스트 정지는 상태 추정임을 유의.

기존 Python 단위 테스트 17개 통과(배출 타이밍 관련 기대값 변경), JS 문법 검사 통과. ESP32 컴파일/실물/Windows WebView2 구동은 미검증.
