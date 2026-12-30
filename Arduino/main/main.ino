#include <Servo.h>
#include <Adafruit_NeoPixel.h>

// Create servos from the servo lib
Servo armServo;
Servo wristServo;

const int ARM_SERVO_ID = 10;
const int WRIST_SERVO_ID = 12;

const int LED_ID = 11;
const int NUM_LEDS = 20;

const int ARM_SERVO_MIN = 500;
const int ARM_SERVO_MAX = 2500;

const int WRIST_SERVO_MIN = 500;
const int WRIST_SERVO_MAX = 2500;

const unsigned long MOVE_INTERVAL_MILLISECONDS = 20;
const int STEP_MICROSECONDS = 10;

const unsigned long PULSE_PERIOD_MS = 3500;
const unsigned long LED_UPDATE_INTERVAL_MS = 20;
const float PULSE_MIN_BRIGHTNESS = 0.08f;

int armDirection = 0;
int wristDirection = 0;
int armMicrosecond = 1500;
int wristMicrosecond = 1500;
unsigned long lastMoveTime = 0;

bool ledPulsing = false;
int pulseR = 0;
int pulseG = 0;
int pulseB = 0;
unsigned long lastLedUpdate = 0;
unsigned long lastStatusTime = 0;
const unsigned long STATUS_INTERVAL_MS = 1000;

Adafruit_NeoPixel strip(NUM_LEDS, LED_ID, NEO_GRB + NEO_KHZ800);

void setup() {
    Serial.begin(115200);
    Serial.println("BOOT");

    armServo.attach(ARM_SERVO_ID, ARM_SERVO_MIN, ARM_SERVO_MAX);
    wristServo.attach(WRIST_SERVO_ID, WRIST_SERVO_MIN, WRIST_SERVO_MAX);

    armServo.writeMicroseconds(armMicrosecond);
    wristServo.writeMicroseconds(wristMicrosecond);

    // set initial pinouts output to OUTPUT
    pinMode(LED_ID, OUTPUT);

    strip.begin();
    strip.setBrightness(150);
    setAllLeds(0, 0, 255);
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
        } else if (cmd == "LED") {
            // Format: LED:R,G,B
            int comma = payload.indexOf(',');
            int comma_2 = payload.indexOf(',', comma + 1);

            // if format valid
            if (comma != -1 && comma_2 != -1) {
                int r = payload.substring(0, comma).toInt();
                int g = payload.substring(comma + 1, comma_2).toInt();
                int b = payload.substring(comma_2 + 1).toInt();

                ledPulsing = false;
                setAllLeds(r, g, b);
                Serial.print("ACK: LED ");
                Serial.println(payload);
            } else {
                Serial.println("ERR: Use format LED:R,G,B");
            }
        } else if (cmd == "PULSE") {
            // Format: PULSE:R,G,B
            int comma = payload.indexOf(',');
            int comma_2 = payload.indexOf(',', comma + 1);

            if (comma != -1 && comma_2 != -1) {
                pulseR = constrain(payload.substring(0, comma).toInt(), 0, 255);
                pulseG = constrain(payload.substring(comma + 1, comma_2).toInt(), 0, 255);
                pulseB = constrain(payload.substring(comma_2 + 1).toInt(), 0, 255);

                ledPulsing = true;
                Serial.print("ACK: PULSE ");
                Serial.println(payload);
            } else {
                Serial.println("ERR: Use format PULSE:R,G,B");
            }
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
        armMicrosecond = constrain(armMicrosecond + (armDirection * STEP_MICROSECONDS), ARM_SERVO_MIN, ARM_SERVO_MAX);
        armServo.writeMicroseconds(armMicrosecond);
    }

    if (wristDirection != 0) {
        wristMicrosecond = constrain(wristMicrosecond + (wristDirection * STEP_MICROSECONDS), WRIST_SERVO_MIN, WRIST_SERVO_MAX);
        wristServo.writeMicroseconds(wristMicrosecond);
    }
}

void updateLeds() {
    if (!ledPulsing) return;
    unsigned long currentTime = millis();
    if (currentTime - lastLedUpdate < LED_UPDATE_INTERVAL_MS) return;
    lastLedUpdate = currentTime;

    float phase = (currentTime % PULSE_PERIOD_MS) / (float)PULSE_PERIOD_MS;
    float wave = 0.5f * (1.0f - cosf(phase * 2.0f * PI));
    float scale = PULSE_MIN_BRIGHTNESS + (1.0f - PULSE_MIN_BRIGHTNESS) * wave;

    setAllLeds((int)(pulseR * scale), (int)(pulseG * scale), (int)(pulseB * scale));
}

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
    Serial.print(" wrist=");
    Serial.print(wristDirection);
    Serial.print("/");
    Serial.print(wristMicrosecond);
    Serial.print(" led=");
    Serial.println(ledPulsing ? "PULSE" : "SOLID");
}

void loop() {
    handleSerial();
    updateServos();
    updateLeds();
    printStatus();
}