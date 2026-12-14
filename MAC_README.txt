WMM 사주 궁합 머신 — macOS 실행 안내

1. ZIP 전체 압축 해제. WMM-main 폴더를 엽니다.
2. Python 3.10 이상이 없다면 https://www.python.org/downloads/macos/ 에서 설치합니다.
   Intel / Apple Silicon 지원 Python 3 설치를 권장합니다. Chrome 설치도 권장합니다.
3. START_WMM.command 더블클릭. 첫 실행에 pyserial 설치를 위해 인터넷이 필요합니다.
   별도 COM 번호 입력 없음. Chrome(없으면 기본 브라우저)이 자동으로 열립니다.
   Terminal 창은 서버이므로 앱 사용 중 닫지 마세요.
4. 앱 오른쪽 위 ⚙ 하드웨어 연결 버튼을 클릭하고 자동 연결을 선택합니다.
   단축키는 fn+F2 또는 Option+Shift+H입니다. 패널은 첫 실행 시 자동으로 열립니다.
   P1/P2/FX가 ROLE 응답을 반환하면 연결됨으로 표시됩니다.
   수동 연결 시 /dev/cu.usbserial-..., /dev/cu.usbmodem... 등의 포트를 선택합니다.
   Arduino IDE 시리얼 모니터를 닫고 연결하세요.
5. 실행 권한 오류가 발생하면 터미널에서 chmod +x 를 입력한 뒤 공백을 두고
   START_WMM.command 파일을 터미널에 드래그해 넣은 다음 Enter를 누릅니다.
   이후 더블클릭하거나 터미널에 파일을 드래그하여 실행합니다.
   macOS 보안 경고가 뜨면 파일 출처를 확인한 후 시스템 설정 > 개인정보 보호 및 보안에서
   해당 파일의 실행 허용 여부를 확인합니다. 시스템 전체 보안을 끌 필요는 없습니다.
6. 포트가 없으면 USB 데이터 케이블/허브 및 ESP32 USB-UART 드라이버를 확인하세요.
   Apple Silicon 노트북에서 USB 액세서리 허용 요청이 뜨면 장치를 확인하고 허용합니다.
   연결 변경은 인트로 화면에서만 가능합니다.

기존 영상, 이미지, 궁합 계산, FX_START/FX_FRAME, P1/P2 펌웨어 모두 유지했습니다.
hardware/Effects/Effects.ino에는 최신 LED+고속 서보 코드를 포함했습니다.
이미 보드에 올린 LED+서보 코드는 그대로 사용할 수 있습니다.
실제 macOS 및 ESP32 장치에서의 작동 검증은 필요합니다.
