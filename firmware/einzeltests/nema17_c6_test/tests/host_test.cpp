// Logic simulation only: no electrical timing, motor or USB validation.
#include <Arduino.h>
#include <iostream>
#include "../nema17_c6_test.ino"
void reset(uint64_t time=0) {
  nowUs=time; stopTime=UINT64_MAX; stopPulse=-1; injected=false;
  events.clear(); Serial.input.clear();
  for (int &p:pins) p=LOW;
  setup();
  assert(events.empty() && pins[20]==HIGH && pins[18]==LOW);
}
void idle() { assert(pins[20]==HIGH && pins[18]==LOW); }
void command(char c) { Serial.input.push_back(c); loop(); }
int main() {
  uint64_t duration[8]={};
  const unsigned expectedHz[]={133,400,800,133,400,800,1200,1600};
  for (int mode=1; mode<=8; ++mode) {
    reset(); auto start=nowUs; command(char('0'+mode)); idle();
    const int n=mode<=3 ? 800 : 1600;
    assert(events.size()==size_t(2*n));
    for (int i=0;i<2*n;++i) assert(events[i].dir==(i<n ? LOW : HIGH));
    assert(events[n].time-events[n-1].time>=500000);
    duration[mode-1]=nowUs-start;
    for (int i=1;i<n;++i) {
      const auto dt=events[i].time-events[i-1].time;
      assert(dt>=uint32_t(1000000/expectedHz[mode-1]));
    }
    // Stop during the between-leg holding pause: no return pulses.
    const auto duringPause=events[n-1].time+100000;
    reset(); stopTime=duringPause; command(char('0'+mode)); idle();
    assert(events.size()==size_t(n));
    // Stop before first pulse, in outward leg and in return leg.
    for (int count:{0,1,100,n+10}) {
      reset(); stopPulse=count; command(char('0'+mode)); idle();
      assert(events.size()==size_t(count));
    }
  }
  assert(duration[0]>duration[1] && duration[1]>duration[2]);
  assert(duration[3]>duration[4] && duration[4]>duration[5]);
  assert(duration[5]>duration[6] && duration[6]>duration[7]);
  reset(); Serial.input={'1','6','j'}; loop(); idle();
  assert(events.size()==1600 && Serial.input.empty()); loop(); assert(events.size()==1600);
  reset(); command('?'); command('x'); command('9'); command('0'); command('s'); idle(); assert(events.empty());
  for(char c:{'j','k'}) { reset(); command(c); idle(); assert(events.size()==200); }
  reset(UINT32_MAX-2000000ULL); command('6'); idle(); assert(events.size()==3200);
  std::cout<<"PASS: eight finite profiles, directions, speeds, startup, stop before/during/after outward leg, queued commands, legacy jogs, timer wrap.\n";
  for(int i=0;i<8;++i) std::cout<<"Profile "<<i+1<<": simulated "<<duration[i]/1e6<<" s\n";
}
