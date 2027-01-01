#pragma once
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <deque>
#include <string>
#include <vector>

constexpr int LOW = 0, HIGH = 1, OUTPUT = 1, INPUT_PULLUP = 5;
inline uint64_t fakeUs = 0;
inline std::array<int, 64> pins{};
inline std::vector<std::pair<int, uint64_t>> rises;
struct FakeSerial {
    std::deque<char> input;
    std::string output;
    size_t txBuffer = 256;
    size_t setTxBufferSize(size_t size) { return txBuffer = size; }
    void setTxTimeoutMs(uint32_t) {}
    void begin(int) {}
    int available() { return int(input.size()); }
    char read() {
        char c = input.front();
        input.pop_front();
        return c;
    }
    void printf(const char *format, ...) {
        char buffer[768];
        va_list args;
        va_start(args, format);
        int n = vsnprintf(buffer, sizeof buffer, format, args);
        va_end(args);
        assert(n >= 0 && n < int(sizeof buffer) && size_t(n) < txBuffer);
        output.append(buffer, size_t(n));
    }
};
inline FakeSerial Serial;
inline void digitalWrite(int pin, int value) {
    if (!pins[pin] && value) rises.push_back({pin, fakeUs});
    pins[pin] = value;
}
inline void pinMode(int pin, int mode) { if (mode == INPUT_PULLUP) pins[pin] = HIGH; }
inline int digitalRead(int pin) { return pins[pin]; }
inline uint32_t micros() { return uint32_t(fakeUs); }
inline uint32_t millis() { return uint32_t(fakeUs / 1000); }
inline void delayMicroseconds(uint32_t us) { fakeUs += us; }
inline void delay(uint32_t ms) { fakeUs += uint64_t(ms) * 1000; }
using std::min;
template <class T> T constrain(T v, T lower, T upper) { return std::clamp(v, lower, upper); }
