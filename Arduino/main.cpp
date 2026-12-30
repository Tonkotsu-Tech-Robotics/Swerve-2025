#include <Servo.h>

Servo armServo;
Servo wristServo;
const int ARM_SERVO_ID = 13;
const int WRIST_SERVO_ID = 12;
const int LED_ID = 11;

const int ARM_SERVO_MIN = 500;
const int ARM_SERVO_MAX = 2500;

const int WRIST_SERVO_MIN = 500;
const int WRIST_SERVO_MAX = 2500;

void setup() {
  Serial.begin(115200);
    armServo.attach(ARM_SERVO_ID, 500, 2500);
    wristServo.attach(WRIST_SERVO_ID, 500, 2500);

    armServo.writeMicroseconds(1500);
    wristServo.writeMicroseconds(1500);

    // set initial pinouts output to OUTPUT
    pinMode(ARM_SERVO_ID, OUTPUT);
    pinMode(WRIST_SERVO_ID, OUTPUT);
    pinMode(LED_ID, OUTPUT);
}


void loop() {
    if (Serial.available() > 0) {
    String message = Serial.readStringUntil('\n');
    message.trim(); // Remove any trailing \r or whitespace

    if (message == "ON") {
      digitalWrite(LED_BUILTIN, HIGH);
      Serial.println("ACK: LED turned ON");
    } else if (message == "OFF") {
      digitalWrite(LED_BUILTIN, LOW);
      Serial.println("ACK: LED turned OFF");
    } else if (message.length() > 0) {
      Serial.print("ACK: Received -> ");
      Serial.println(message);
    }
  }
}
