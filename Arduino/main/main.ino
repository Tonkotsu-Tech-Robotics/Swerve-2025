#include <Servo.h>
#include <Adafruit_NeoPixel.h>

// Create servos from the servo lib
Servo armServo;
Servo wristServo;

const int ARM_SERVO_ID = 10;
const int WRIST_SERVO_ID = 12;

const int LED_ID = 11;
const int NUM_LEDS = 20;

const int HARD_SERVO_MIN = 500;
const int HARD_SERVO_MAX = 2500;

int armServoMin = 500;
int armServoMax = 2000;

int wristServoMin = 500;
int wristServoMax = 1500;

const unsigned long MOVE_INTERVAL_MILLISECONDS = 20;
const int STEP_MICROSECONDS = 10;

// const unsigned long PULSE_PERIOD_MS = 3500;
// const unsigned long LED_UPDATE_INTERVAL_MS = 20;
// const float PULSE_MIN_BRIGHTNESS = 0.08f;

int armDirection = 0;
int wristDirection = 0;
int armMicrosecond = 1500;
int wristMicrosecond = 1500;
unsigned long lastMoveTime = 0;

// bool ledPulsing = false;
// int pulseR = 0;
// int pulseG = 0;
// int pulseB = 0;
// unsigned long lastLedUpdate = 0;
unsigned long lastStatusTime = 0;
const unsigned long STATUS_INTERVAL_MS = 1000;

Adafruit_NeoPixel strip(NUM_LEDS, LED_ID, NEO_GRB + NEO_KHZ800);

void setup() {
    Serial.begin(115200);
    Serial.println("BOOT");

    armServo.attach(ARM_SERVO_ID, HARD_SERVO_MIN, HARD_SERVO_MAX);
    wristServo.attach(WRIST_SERVO_ID, HARD_SERVO_MIN, HARD_SERVO_MAX);

    armServo.writeMicroseconds(armMicrosecond);
    wristServo.writeMicroseconds(wristMicrosecond);

    // set initial pinouts output to OUTPUT
    // pinMode(LED_ID, OUTPUT);

    strip.begin();
    strip.setBrightness(150);
    setAllLeds(0, 180, 255); // solid light blue
    Serial.println("READY");
}

void setAllLeds(int r, int g, int b) {
    r = constrain(r, 0, 255);
    g = constrain(g, 0, 255);
    b = constrain(b, 0, 255);

    uint32_t color = strip.Color(r, g, b);
    for (int i = 0; i < NUM_LEDS; i++) {
        strip.setPixelColor(i, color);
    }
    strip.show();
}

void handleSerial() {
    if (Serial.available() > 0) {
        String message = Serial.readStringUntil('\n');
        message.trim();
        Serial.print("RX: ");
        Serial.println(message);

        int separator = message.indexOf(':');
        if (separator == -1) {
            Serial.println("ERR: Use format CMD:VALUE");
            return;
        }

        String cmd = message.substring(0, separator);
        String payload = message.substring(separator + 1);

        // selector between different 
        if (cmd == "ARM") {
            armDirection = constrain(payload.toInt(), -1, 1);
            Serial.print("ACK: ARM DIRECTION ");
            Serial.println(armDirection);
        } else if (cmd == "WRIST") {
            wristDirection = constrain(payload.toInt(), -1, 1);
            Serial.print("ACK: WRIST DIRECTION ");
            Serial.println(wristDirection);
        } else if (cmd == "ARM_LIMITS") {
            // Format: ARM_LIMITS:MIN,MAX
            int comma = payload.indexOf(',');
            if (comma != -1) {
                int newMin = constrain(payload.substring(0, comma).toInt(), HARD_SERVO_MIN, HARD_SERVO_MAX);
                int newMax = constrain(payload.substring(comma + 1).toInt(), HARD_SERVO_MIN, HARD_SERVO_MAX);
                if (newMin < newMax) {
                    armServoMin = newMin;
                    armServoMax = newMax;
                    int clamped = constrain(armMicrosecond, armServoMin, armServoMax);
                    if (clamped != armMicrosecond) {
                        armMicrosecond = clamped;
                        armServo.writeMicroseconds(armMicrosecond);
                    }
                    Serial.print("ACK: ARM_LIMITS ");
                    Serial.print(armServoMin);
                    Serial.print(",");
                    Serial.println(armServoMax);
                } else {
                    Serial.println("ERR: ARM_LIMITS requires MIN < MAX");
                }
            } else {
                Serial.println("ERR: Use format ARM_LIMITS:MIN,MAX");
            }
        } else if (cmd == "WRIST_LIMITS") {
            // Format: WRIST_LIMITS:MIN,MAX
            int comma = payload.indexOf(',');
            if (comma != -1) {
                int newMin = constrain(payload.substring(0, comma).toInt(), HARD_SERVO_MIN, HARD_SERVO_MAX);
                int newMax = constrain(payload.substring(comma + 1).toInt(), HARD_SERVO_MIN, HARD_SERVO_MAX);
                if (newMin < newMax) {
                    wristServoMin = newMin;
                    wristServoMax = newMax;
                    int clamped = constrain(wristMicrosecond, wristServoMin, wristServoMax);
                    if (clamped != wristMicrosecond) {
                        wristMicrosecond = clamped;
                        wristServo.writeMicroseconds(wristMicrosecond);
                    }
                    Serial.print("ACK: WRIST_LIMITS ");
                    Serial.print(wristServoMin);
                    Serial.print(",");
                    Serial.println(wristServoMax);
                } else {
                    Serial.println("ERR: WRIST_LIMITS requires MIN < MAX");
                }
            } else {
                Serial.println("ERR: Use format WRIST_LIMITS:MIN,MAX");
            }
        } else if (cmd == "LED") {
            // Format: LED:R,G,B
            int comma = payload.indexOf(',');
            int comma_2 = payload.indexOf(',', comma + 1);

            if (comma != -1 && comma_2 != -1) {
                int r = payload.substring(0, comma).toInt();
                int g = payload.substring(comma + 1, comma_2).toInt();
                int b = payload.substring(comma_2 + 1).toInt();

                setAllLeds(r, g, b);
                Serial.print("ACK: LED ");
                Serial.println(payload);
            } else {
                Serial.println("ERR: Use format LED:R,G,B");
            }
        } else if (cmd == "PULSE") {
            // Pulsing disabled to avoid Servo interrupt jitter
            Serial.println("ACK: PULSE (disabled)");
        } else {
            Serial.println("ERR: Unknown command");
        }
    }
}

void updateServos() {
    unsigned long currentTime = millis();
    if (currentTime - lastMoveTime < MOVE_INTERVAL_MILLISECONDS) return;
    lastMoveTime = currentTime;

    if (armDirection != 0) {
        armMicrosecond = constrain(armMicrosecond + (armDirection * STEP_MICROSECONDS), armServoMin, armServoMax);
        armServo.writeMicroseconds(armMicrosecond);
    }

    if (wristDirection != 0) {
        wristMicrosecond = constrain(wristMicrosecond + (wristDirection * STEP_MICROSECONDS), wristServoMin, wristServoMax);
        wristServo.writeMicroseconds(wristMicrosecond);
    }
}

// void updateLeds() {
//     if (!ledPulsing) return;
//     unsigned long currentTime = millis();
//     if (currentTime - lastLedUpdate < LED_UPDATE_INTERVAL_MS) return;
//     lastLedUpdate = currentTime;
//
//     float phase = (currentTime % PULSE_PERIOD_MS) / (float)PULSE_PERIOD_MS;
//     float wave = 0.5f * (1.0f - cosf(phase * 2.0f * PI));
//     float scale = PULSE_MIN_BRIGHTNESS + (1.0f - PULSE_MIN_BRIGHTNESS) * wave;
//
//     setAllLeds((int)(pulseR * scale), (int)(pulseG * scale), (int)(pulseB * scale));
// }

void printStatus() {
    unsigned long currentTime = millis();
    if (currentTime - lastStatusTime < STATUS_INTERVAL_MS) return;
    lastStatusTime = currentTime;

    Serial.print("STATUS: up=");
    Serial.print(currentTime / 1000.0f, 1);
    Serial.print("s arm=");
    Serial.print(armDirection);
    Serial.print("/");
    Serial.print(armMicrosecond);
    Serial.print("[");
    Serial.print(armServoMin);
    Serial.print("..");
    Serial.print(armServoMax);
    Serial.print("] wrist=");
    Serial.print(wristDirection);
    Serial.print("/");
    Serial.print(wristMicrosecond);
    Serial.print("[");
    Serial.print(wristServoMin);
    Serial.print("..");
    Serial.print(wristServoMax);
    Serial.println("]");
}

void loop() {
    handleSerial();
    updateServos();
    // updateLeds();
    printStatus();
}