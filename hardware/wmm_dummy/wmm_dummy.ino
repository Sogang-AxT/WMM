// 임시 시리얼 규격. 모터와 센서 핀은 하드웨어 확정 후 연결한다.
// 컨트롤러에서 날짜 확정 또는 터치 시 아래 함수를 호출한다.
void confirmBirthday(byte player, const char* isoDate) {
  Serial.print("BIRTHDAY ");
  Serial.print(player);
  Serial.print(' ');
  Serial.println(isoDate);
}

void touchSensor(byte player) {
  Serial.print("TOUCH ");
  Serial.println(player);
}

void setup() {
  Serial.begin(115200);
}

void loop() {
  if (Serial.available()) {
    String command = Serial.readStringUntil('\n');
    command.trim();
    if (command.startsWith("LED BOTH ")) {
      // TODO: 두 컨트롤러의 LED 레벨(0~5) 적용.
      Serial.println("DUMMY " + command);
    } else if (command == "DISPENSE 1") {
      // TODO: 캡슐 한 개를 배출하는 모터 동작으로 교체.
      Serial.println("DUMMY DISPENSE 1");
    }
  }
}
