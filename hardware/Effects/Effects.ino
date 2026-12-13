#include <Arduino.h>
#include <Adafruit_NeoPixel.h>
#include <stdio.h>
#include <string.h>

constexpr int N = 150;
Adafruit_NeoPixel a(N,25,NEO_GRB+NEO_KHZ800);
Adafruit_NeoPixel b(N,26,NEO_GRB+NEO_KHZ800);
bool active=false, full=false;
int lit=0;
char buf[96]; size_t used=0; bool overflow=false;

void draw(int energy){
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
void handle(const char *s){
  if(!strcmp(s,"WHO")){Serial.println("ROLE FX");return;}
  if(!strcmp(s,"RESET")){
    active=false; full=false; lit=0; draw(0);
    Serial.println("EVENT FX_RESET");return;
  }
  if(!strcmp(s,"FX_START")){
    active=true; full=false; lit=0; draw(0);
    Serial.println("EVENT FX_START");return;
  }
  int count,energy; char extra;
  if(sscanf(s,"FX_FRAME %d %d %c",&count,&energy,&extra)==2 && count>=0 && count<=N && energy>=0 && energy<=100){
    if(!active){Serial.println("ERR NO_FX_START");return;}
    if(count>lit)lit=count;
    draw(energy);
    Serial.printf("EVENT LED %d/150 ENERGY %d\n",lit,energy);
    if(lit==N&&!full){full=true;Serial.println("EVENT LED_FULL");Serial.println("EVENT FX_DONE");}
    return;
  }
  Serial.print("ERR UNKNOWN ");Serial.println(s);
}
void setup(){
  Serial.begin(115200);
  a.begin(); b.begin(); a.setBrightness(50); b.setBrightness(50);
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
  delay(1);
}
