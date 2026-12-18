#include <Arduino.h>
#include <Adafruit_NeoPixel.h>
#include <ESP32Servo.h>
#include <stdio.h>
#include <string.h>

constexpr int N = 150;
Adafruit_NeoPixel a(N,25,NEO_GRB+NEO_KHZ800);
Adafruit_NeoPixel b(N,26,NEO_GRB+NEO_KHZ800);
// Servo: direct 90-degree movement, return command after 500 ms.
constexpr int SERVO_PIN=27, SECOND_SERVO_PIN=14;
constexpr int SERVO_CLOSED=20, SERVO_OPEN=110;
constexpr uint32_t SERVO_HOLD_MS=500, SERVO_RETURN_MS=500;
Servo gate, secondGate;
Servo *movingGate=&gate;
enum ServoPhase { SERVO_IDLE, SERVO_HOLDING, SERVO_RETURNING };
ServoPhase servoPhase=SERVO_IDLE;
uint32_t servoAt=0;
bool active=false, full=false;
int lit=0;
bool testingLED=false;
uint32_t testAt=0;
char buf[96]; size_t used=0; bool overflow=false;

void draw(int energy){
  testingLED=false;
  for(int i=0;i<N;i++){
    uint32_t c=0;
    if(i<lit){
      if(lit==N) c=a.Color(255,180,65);
      else c=a.ColorHSV(uint16_t(i*420+energy*310),230,80+energy*175/100);
    }
    a.setPixelColor(i,c); b.setPixelColor(i,c);
  }
  a.show(); b.show();
}
void openGate(Servo &motor){
  movingGate=&motor;
  motor.write(SERVO_OPEN);
  servoPhase=SERVO_HOLDING;
  servoAt=millis();
  Serial.println("EVENT SERVO_OPEN");
}
void updateServo(){
  uint32_t now=millis();
  if(servoPhase==SERVO_HOLDING && uint32_t(now-servoAt)>=SERVO_HOLD_MS){
    movingGate->write(SERVO_CLOSED);
    servoPhase=SERVO_RETURNING;
    servoAt=now;
    Serial.println("EVENT SERVO_RETURN");
  }else if(servoPhase==SERVO_RETURNING && uint32_t(now-servoAt)>=SERVO_RETURN_MS){
    servoPhase=SERVO_IDLE;
    Serial.println("EVENT FX_DONE");
  }
}
void handle(const char *s){
  if(!strcmp(s,"WHO")){Serial.println("ROLE FX");return;}
  if(!strcmp(s,"RESET")){
    active=false; full=false; lit=0;
    servoPhase=SERVO_IDLE; movingGate->write(SERVO_CLOSED); draw(0);
    Serial.println("EVENT FX_RESET");return;
  }
  if(!strcmp(s,"FX_START")){
    if(active || servoPhase!=SERVO_IDLE) return;
    active=true; full=false; lit=0; draw(0);
    Serial.println("EVENT FX_START");return;
  }
  // Manual test only while idle; no LED or application required.
  if(!strcmp(s,"SERVO_TEST") || !strcmp(s,"SERVO_TEST 27") || !strcmp(s,"SERVO_TEST 14")){
    if(active || servoPhase!=SERVO_IDLE){Serial.println("ERR BUSY");return;}
    if(!strcmp(s,"SERVO_TEST 14")){
      // Leave GPIO 14 untouched until its first manual test.
      if(!secondGate.attached()){
        secondGate.setPeriodHertz(50);
        secondGate.attach(SECOND_SERVO_PIN,1000,2000);
        if(!secondGate.attached()){Serial.println("ERR SERVO_ATTACH 14");return;}
      }
      openGate(secondGate);
    }else{
      openGate(gate);
    }
    return;
  }
  int count,energy; char extra,strip;
  if(!strcmp(s,"LED_OFF")){
    if(active){Serial.println("ERR BUSY");return;}
    draw(0); Serial.println("EVENT LED_OFF");return;
  }
  if(sscanf(s,"LED_TEST %c %d %c",&strip,&count,&extra)==2 &&
     (strip=='A'||strip=='B') && count>=0 && count<=N){
    if(active){Serial.println("ERR BUSY");return;}
    a.clear(); b.clear();
    Adafruit_NeoPixel &target = strip=='A' ? a : b;
    uint32_t color=target.Color(255,180,65);
    if(count==0) target.fill(color);
    else target.setPixelColor(count-1,color);
    a.show(); b.show();
    testingLED=true; testAt=millis();
    Serial.printf("EVENT LED_TEST %c %d\n",strip,count);
    return;
  }
  if(sscanf(s,"FX_FRAME %d %d %c",&count,&energy,&extra)==2 && count>=0 && count<=N && energy>=0 && energy<=100){
    if(!active){Serial.println("ERR NO_FX_START");return;}
    if(count>lit)lit=count;
    draw(energy);
    Serial.printf("EVENT LED %d/150 ENERGY %d\n",lit,energy);
    if(lit==N&&!full){full=true;Serial.println("EVENT LED_FULL");openGate(gate);}
    return;
  }
  Serial.print("ERR UNKNOWN ");Serial.println(s);
}
void setup(){
  Serial.begin(115200);
  a.begin(); b.begin(); a.setBrightness(50); b.setBrightness(50);
  gate.setPeriodHertz(50);
  gate.attach(SERVO_PIN,1000,2000);
  gate.write(SERVO_CLOSED);
  draw(0); Serial.println("ROLE FX");
}
void loop(){
  while(Serial.available()){
    char c=Serial.read();
    if(c=='\r')continue;
    if(c=='\n'){
      if(!overflow&&used){buf[used]=0;handle(buf);}
      used=0;overflow=false;
    }else if(!overflow){
      if(used<sizeof(buf)-1)buf[used++]=c;else overflow=true;
    }
  }
  updateServo();
  if(testingLED && uint32_t(millis()-testAt)>=3000) draw(0);
  delay(1);
}
