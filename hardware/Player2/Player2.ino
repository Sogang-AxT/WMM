#include <Arduino.h>
#include <string.h>
constexpr uint8_t PLAYER = 2;
const uint8_t PINS[10]={13,14,16,17,18,19,21,22,23,25};
constexpr uint8_t PIEZO_PIN=34;
constexpr int PIEZO_THRESHOLD=350; // raw ADC 0..4095; calibrate
constexpr uint32_t PIEZO_COOLDOWN_MS=700;
constexpr bool DEBUG_PIEZO=false;
bool raw[10], stable[10];
uint32_t changed[10], lastHit=0, lastReport=0;
int peak=0; bool armed=true;
char buf[32]; size_t used=0; bool overflow=false;
void role(){ Serial.printf("ROLE P%u\n", unsigned(PLAYER)); }
void setup(){
  Serial.begin(115200);
  analogReadResolution(12);
  pinMode(PIEZO_PIN,INPUT);
  for(int i=0;i<10;i++){
    pinMode(PINS[i],INPUT_PULLUP);
    raw[i]=stable[i]=(digitalRead(PINS[i])==LOW);
    changed[i]=millis();
  }
  role();
}
void loop(){
  while(Serial.available()){
    char c=Serial.read(); if(c=='\r')continue;
    if(c=='\n') {buf[used]=0; if(!overflow&&!strcmp(buf,"WHO"))role();
      else if(!overflow&&!strcmp(buf,"KEYS")){
        Serial.print("KEYS");
        for(int i=0;i<10;i++) if(stable[i]) Serial.printf(" %d",i);
        Serial.println();
      }
      used=0;overflow=false;
    }
    else if(!overflow){if(used<sizeof(buf)-1)buf[used++]=c;else overflow=true;}
  }
  uint32_t now=millis();
  for(int i=0;i<10;i++){
    bool v=digitalRead(PINS[i])==LOW;
    if(v!=raw[i]){raw[i]=v;changed[i]=now;}
    if(v!=stable[i]&&uint32_t(now-changed[i])>=25){
      stable[i]=v; if(v)Serial.printf("KEY %u %u\n",unsigned(PLAYER),unsigned(i));
    }
  }
  int v=analogRead(PIEZO_PIN); if(v>peak)peak=v;
  if(v<PIEZO_THRESHOLD/3 && uint32_t(now-lastHit)>=PIEZO_COOLDOWN_MS)armed=true;
  if(armed&&v>=PIEZO_THRESHOLD){
    armed=false;lastHit=now;Serial.printf("TOUCH %u\n",unsigned(PLAYER));
  }
  if(uint32_t(now-lastReport)>=100){
    if(DEBUG_PIEZO)Serial.printf("PIEZO %u %d\n",unsigned(PLAYER),peak);
    lastReport=now;peak=0;
  }
  delayMicroseconds(500);
}
