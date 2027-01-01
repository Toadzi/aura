#pragma once
#include <cstdint>
#include <deque>
#include <vector>
#include <cassert>
#include <limits>
constexpr int LOW=0, HIGH=1, OUTPUT=1;
inline uint64_t nowUs=0, stopTime=std::numeric_limits<uint64_t>::max();
inline int pins[32]={};
inline int stopPulse=-1;
inline bool injected=false;
struct Pulse { uint64_t time; int dir; };
inline std::vector<Pulse> events;
struct FakeSerial {
  std::deque<char> input;
  void begin(int) {}
  int available() {
    if (!injected && (nowUs>=stopTime || (stopPulse>=0 && int(events.size())>=stopPulse))) {
      input.push_back('s'); injected=true;
    }
    return int(input.size());
  }
  char read() { char c=input.front(); input.pop_front(); return c; }
  template<class T> void print(T) {}
  template<class T> void println(T) {}
};
inline FakeSerial Serial;
inline void digitalWrite(int pin, int value) {
  if (pin==18 && value==HIGH && pins[pin]==LOW) {
    assert(pins[20]==LOW);
    events.push_back({nowUs,pins[19]});
  }
  pins[pin]=value;
}
inline void pinMode(int, int) {}
inline uint32_t micros() { return uint32_t(nowUs); }
inline void delayMicroseconds(uint32_t us) { nowUs+=us; }
inline void delay(uint32_t ms) { nowUs+=uint64_t(ms)*1000; }
