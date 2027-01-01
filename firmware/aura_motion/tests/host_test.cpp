#define CONFIG_IDF_TARGET_ESP32C6 1
#include "../aura_motion.ino"

#include <chrono>
#include <poll.h>
#include <unistd.h>

void feed(const std::string& data) {
    Serial.input.insert(Serial.input.end(), data.begin(), data.end());
}

std::string command(const std::string& text) {
    static int sequence = 0;
    Serial.output.clear();
    feed(std::to_string(++sequence) + " " + text + "\n");
    while (Serial.available()) loop();
    return Serial.output;
}

void expect(const std::string& text, const char* response) {
    assert(command(text).find(response) != std::string::npos);
}

void tick(int milliseconds, bool keepalive = true) {
    for (int i = 0; i < milliseconds; ++i) {
        if (keepalive && i % 250 == 0) command("PING");
        fakeUs += 1000;
        loop();
    }
}

unsigned pulses(int pin) {
    unsigned count = 0;
    for (auto event : rises) if (event.first == pin) ++count;
    return count;
}

void test() {
    setup();
    assert(pins[pan.enable] == HIGH && pins[tilt.enable] == HIGH);
    expect("MOVE PAN 1000", "hello_required");
    expect("HELLO", "\"protocol\":1");
    expect("ARM PAN", "axis_config_required");
    expect("AXIS_CFG PAN 4 3200 0", "bad_axis_config");
    expect("AXIS_CFG PAN 3 3200 0", "\"ok\":true");
    expect("AXIS_CFG TILT 2 3200 0", "\"ok\":true");
    expect("ARM PAN", "zero_required");
    expect("LED LOWER 0 0 0", "led_config_required");
    expect("LED_CFG LOWER 2 GRB", "\"ok\":true");
    expect("LED_CFG UPPER 3 GRBW", "\"ok\":true");
    expect("LED LOWER 64 0 1", "\"ok\":true");
    assert(lights.back().first == lower.pin && lights.back().second.size() == 49);
    expect("LED UPPER 0 1 0 64", "\"ok\":true");
    assert(lights.back().first == upper.pin && lights.back().second.size() == 97);
    expect("LED LOWER 65 0 0", "bad_color");

    expect("ZERO PAN", "\"ok\":true"); expect("ZERO TILT", "\"ok\":true");
    expect("ARM PAN", "\"ok\":true"); expect("ARM TILT", "\"ok\":true");
    expect("AXIS_CFG PAN 1 3200 0", "axis_armed");
    expect("MOVE PAN 35001", "outside_limit"); expect("MOVE TILT -10001", "outside_limit");
    expect("MOVE TILT 10001", "outside_limit");
    expect("MOVE PAN 2500", "\"ok\":true"); expect("MOVE TILT -1000", "\"ok\":true");
    expect("MOVE PAN 1000", "axis_busy");
    assert(!pulses(pan.step) && !pulses(tilt.step));
    tick(1100);
    assert(pan.position == 67 && tilt.position == -18);
    assert(pulses(pan.step) == 67 && pulses(tilt.step) == 18);
    assert(pins[pan.dir] == HIGH && pins[tilt.dir] == LOW);
    assert(pins[pan.enable] == LOW && pins[tilt.enable] == LOW);
    expect("MOVE PAN 0", "\"ok\":true");
    tick(80);
    const auto stopped = pulses(pan.step);
    expect("STOP", "\"ok\":true");
    tick(1500, false);
    assert(pins[pan.enable] == HIGH && pins[tilt.enable] == HIGH && pulses(pan.step) == stopped);
    assert(!pan.zeroed && !tilt.zeroed);
    expect("ARM PAN", "hello_required");

    expect("HELLO", "\"protocol\":1");
    expect("ZERO PAN", "\"ok\":true"); expect("ARM PAN", "\"ok\":true");
    expect("MOVE PAN 35000", "\"ok\":true");
    tick(1250, false);
    assert(!pan.armed && !pan.zeroed && !session);
    assert(pan.position > 0 && pan.position < limitSteps(pan));
    for (const auto& led : lights.back().second)
        assert(!led.level0 || led.duration0 == 7);

    expect("HELLO", "\"protocol\":1");
    expect("ZERO PAN", "\"ok\":true"); expect("ARM PAN", "\"ok\":true");
    const auto before=pulses(pan.step);
    feed(std::string(143, '1')+" MOVE PAN 2500\n");
    while (Serial.available()) loop();
    tick(350);
    assert(pulses(pan.step)==before);
    expect("STOP", "\"ok\":true");
    expect("AXIS_CFG PAN 1 3200 1", "\"ok\":true");
    expect("ZERO PAN", "\"ok\":true"); expect("ARM PAN", "\"ok\":true");
    expect("MOVE PAN 3600", "\"ok\":true");
    tick(750);
    assert(pan.position == 32 && pins[pan.dir] == LOW);

    // Tilt direkt gekoppelt (1:1): volle ±10°, auf ganze Impulse innerhalb der Grenze gerundet.
    expect("STOP", "\"ok\":true");
    expect("AXIS_CFG TILT 1 3200 0", "\"ok\":true");
    expect("ZERO TILT", "\"ok\":true"); expect("ARM TILT", "\"ok\":true");
    expect("MOVE TILT 10000", "\"ok\":true");
    tick(2000);
    assert(!moving(tilt) && tilt.position == 88 && pins[tilt.dir] == HIGH);
    expect("MOVE TILT -10000", "\"ok\":true");
    tick(3000);
    assert(!moving(tilt) && tilt.position == -88 && pins[tilt.dir] == LOW);
    expect("MOVE TILT 0", "\"ok\":true");
    tick(2000);
    assert(!moving(tilt) && tilt.position == 0 && pins[pan.enable] == HIGH);
    expect("STOP", "\"ok\":true");
    assert(pins[tilt.enable] == HIGH);

    // Startfahrt: 222 Impulse nach oben, höchstens 80 Hz, danach Mitte mit normalen Grenzen.
    expect("HELLO", "\"protocol\":1");
    expect("HOME PAN", "home_unsupported");
    for (const char *config : {"2 3200 0", "1 6400 0", "1 3200 1"}) {
        expect(std::string("AXIS_CFG TILT ") + config, "\"ok\":true");
        expect("HOME TILT", "home_config_required");
    }
    assert(pins[tilt.enable] == HIGH);
    expect("AXIS_CFG TILT 1 3200 0", "\"ok\":true");
    rises.clear();
    expect("HOME TILT", "\"ok\":true");
    assert(tilt.position == -222 && pins[tilt.enable] == LOW && pins[tilt.dir] == HIGH);
    tick(150);
    assert(!pulses(tilt.step));
    expect("MOVE TILT 0", "axis_busy"); expect("HOME TILT", "axis_armed");
    tick(3400);
    assert(!moving(tilt) && tilt.position == 0 && tilt.zeroed && tilt.armed);
    assert(pulses(tilt.step) == 222 && pins[pan.enable] == HIGH);
    for (size_t i = 1; i < rises.size(); ++i) assert(rises[i].second - rises[i-1].second >= 12000);
    expect("HOME TILT", "axis_armed");
    expect("MOVE TILT 10001", "outside_limit");
    rises.clear();
    expect("MOVE TILT 10000", "\"ok\":true");
    unsigned dauer = 0;
    while (moving(tilt) && dauer < 2000) { tick(1); ++dauer; }
    assert(tilt.position == 88 && dauer < 900);   // wieder mit bis zu 160 Hz, mit 80 Hz über 1100 ms
    expect("STOP", "\"ok\":true");
    // Abbruch während der Startfahrt: Treiber aus, keine Mitte, kein Weiterfahren.
    for (bool watchdog : {false, true}) {
        expect("HELLO", "\"protocol\":1");
        expect("HOME TILT", "\"ok\":true");
        tick(700);
        assert(moving(tilt));
        if (watchdog) tick(1300, false); else expect("STOP", "\"ok\":true");
        const auto halted = pulses(tilt.step);
        assert(pins[tilt.enable] == HIGH && !tilt.zeroed && !tilt.homing && tilt.position < 0);
        tick(300, false);
        assert(pulses(tilt.step) == halted);
    }

    // Schnelle Schwünge: nur unten, bis ±10°, höchstens 600 Hz. Danach gilt wieder 300 Hz.
    expect("HELLO", "\"protocol\":1");
    expect("AXIS_CFG PAN 3 3200 0", "\"ok\":true");
    expect("FAST PAN 1000", "axis_disarmed");
    expect("ZERO PAN", "\"ok\":true"); expect("ARM PAN", "\"ok\":true");
    expect("FAST TILT 1000", "fast_unsupported");
    expect("FAST PAN 10001", "outside_limit"); expect("FAST PAN -10001", "outside_limit");
    tick(300);
    auto run = [](const std::string &text, uint64_t shortest) {
        rises.clear();
        const uint64_t origin = fakeUs;
        expect(text, "\"ok\":true");
        for (uint32_t i = 0; moving(pan); ++i) {
            if (i % 2000 == 0) command("PING");
            fakeUs += 100;
            loop();
        }
        uint64_t last = 0;
        unsigned extra = 0;
        for (auto event : rises) {
            if (event.first != pan.step) { assert(event.first == pan.dir); ++extra; continue; }
            assert(!last || event.second - last >= shortest);
            last = event.second;
        }
        assert(extra <= 1);   // nur die Richtungsleitung
        return fakeUs - origin;
    };
    run("FAST PAN 10000", 1666);
    assert(pan.position == 267);
    const auto quick = run("FAST PAN -10000", 1666);
    assert(pan.position == -267);
    const auto slow = run("MOVE PAN 10000", 3333);
    assert(pan.position == 267 && quick < 1400000 && slow > 1900000);
    run("MOVE PAN 12000", 3333);
    expect("FAST PAN 0", "outside_limit");   // Start ausserhalb von ±10°
    expect("STOP", "\"ok\":true");
    assert(!pan.fast && pins[pan.enable] == HIGH);

    // Licht während der Fahrt: beide Streifen folgen, der Schritttakt bleibt gleich.
    expect("HELLO", "\"led_while_moving\":true");
    expect("AXIS_CFG PAN 3 3200 0", "\"ok\":true");
    expect("LED_CFG LOWER 23 GRB", "\"ok\":true"); expect("LED_CFG UPPER 16 GRB", "\"ok\":true");
    auto drive = [](bool light) {
        for (const char *axis : {"PAN", "TILT"}) {
            expect(std::string("ZERO ") + axis, "\"ok\":true");
            expect(std::string("ARM ") + axis, "\"ok\":true");
        }
        tick(300);
        rises.clear();
        lights.clear();
        const uint64_t origin = fakeUs;
        expect("MOVE PAN 10000", "\"ok\":true"); expect("MOVE TILT 8000", "\"ok\":true");
        unsigned sent = 0;
        for (uint32_t i = 0; moving(pan) || moving(tilt); ++i) {
            if (light && i % 400 == 0) {
                const std::string value = std::to_string(1 + sent++ % 60);
                expect("LED LOWER " + value + " 0 0", "\"ok\":true");
                expect("LED UPPER 0 0 " + value, "\"ok\":true");
            }
            if (i % 2000 == 0) command("PING");
            fakeUs += 100;
            const size_t before = lights.size();
            loop();
            if (lights.size() > before) assert(timeForLeds(pan) && timeForLeds(tilt));
        }
        assert(pan.position == 267 && tilt.position == 71);
        std::vector<std::pair<int, uint64_t>> steps;
        for (auto event : rises)
            if (event.first == pan.step || event.first == tilt.step)
                steps.push_back({event.first, event.second - origin});
        unsigned frames[2] = {};
        for (const auto &frame : lights) ++frames[frame.first == upper.pin];
        if (light) assert(sent > 20 && frames[0] + 1 >= sent && frames[1] + 1 >= sent);
        else assert(lights.empty());
        // Zwei Farben direkt nacheinander: die zweite darf nicht verloren gehen.
        expect("LED LOWER 9 0 0", "\"ok\":true"); expect("LED LOWER 0 0 0", "\"ok\":true");
        tick(5);
        for (const auto &bit : lights.back().second) assert(!bit.level0 || bit.duration0 == 7);
        // Längenwechsel direkt nach einer Hintergrundausgabe.
        expect("LED LOWER 9 0 0", "\"ok\":true");
        assert(command("LED_CFG LOWER 23 GRB").find("led_error") == std::string::npos);
        expect("STOP", "\"ok\":true");
        tick(5);
        return steps;
    };
    const auto dark = drive(false);
    assert(dark.size() == 267 + 71 && drive(true) == dark);

    // Taster: prellender Druck zählt einmal, offener Eingang gilt als losgelassen.
    const char *open = "\"tilt_switch\":{\"pressed\":false,\"presses\":0,\"edges\":0}";
    expect("HELLO", open);
    for (int level : {LOW, HIGH, LOW}) { pins[tiltSwitch.pin] = level; tick(2); }
    assert(!tiltSwitch.pressed);
    tick(15);
    expect("STATUS", "\"tilt_switch\":{\"pressed\":true,\"presses\":1,\"edges\":3}");
    pins[tiltSwitch.pin] = HIGH;
    tick(15);
    expect("STATUS", "\"tilt_switch\":{\"pressed\":false,\"presses\":1,\"edges\":4}");
    assert(pins[pan.enable] == HIGH && pins[tilt.enable] == HIGH);
    puts("AURA firmware host tests passed.");
}

void serve() {
    setup();
    auto origin=std::chrono::steady_clock::now();
    for (;;) {
        pollfd io{STDIN_FILENO,POLLIN,0};
        if (poll(&io,1,1)>0) {
            char buffer[128];
            auto bytes=read(STDIN_FILENO,buffer,sizeof buffer);
            if (bytes<=0) return;
            feed(std::string(buffer,size_t(bytes)));
        }
        fakeUs = uint64_t(std::chrono::duration_cast<std::chrono::microseconds>(
            std::chrono::steady_clock::now()-origin).count());
        loop();
        if (!Serial.output.empty()) {
            fputs(Serial.output.c_str(),stdout);
            fflush(stdout);
            Serial.output.clear();
        }
    }
}

int main(int argc, char **) {
    if (argc > 1) serve();
    else test();
}
