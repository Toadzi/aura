#pragma once
#include <cstddef>
#include <cstdint>
constexpr int RMT_TX_MODE = 0;
constexpr int RMT_MEM_NUM_BLOCKS_1 = 1;
union rmt_data_t {
    struct {
        uint32_t duration0:15, level0:1, duration1:15, level1:1;
    };
    uint32_t val;
};
inline std::vector<std::pair<int, std::vector<rmt_data_t>>> lights;
inline bool rmtInit(int, int, int, uint32_t) { return true; }
inline bool rmtSetEOT(int, int) { return true; }
// Hintergrundausgabe: 25 Takte zu 50 ns je Symbol, danach ist der Pin wieder frei.
inline std::array<uint64_t, 64> rmtBusyUntil{};
inline bool rmtTransmitCompleted(int pin) { return fakeUs >= rmtBusyUntil[pin]; }
inline bool rmtWriteAsync(int pin, rmt_data_t *data, size_t length) {
    if (!rmtTransmitCompleted(pin)) return false;
    lights.push_back({pin, {data, data + length}});
    rmtBusyUntil[pin] = fakeUs + length * 5 / 4 + 320;
    return true;
}
inline bool rmtWrite(int pin, rmt_data_t *data, size_t length, uint32_t) {
    if (!rmtTransmitCompleted(pin)) return false;
    lights.push_back({pin, {data, data + length}});
    return true;
}
