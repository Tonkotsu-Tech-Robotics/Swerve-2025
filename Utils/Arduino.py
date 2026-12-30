import serial
import time

PORT = ""
BAUD = 115200

class ArduinoController:
    def __init__(self, port: str = PORT, baud: int = BAUD):
        self.serial = serial.Serial(port, baud, timeout=1)
        time.sleep(2)
        self.serial.reset_input_buffer()
        self._last_arm = None
        self._last_wrist = None
        self._last_led = None
        
    def send(self, message: str):
        print(f"[ARD TX] {message}")
        self.serial.write(f"{message}\n".encode("utf-8"))

    def poll(self):
        """Non-blocking read of any lines printed by the Arduino."""
        while self.serial.is_open and self.serial.in_waiting > 0:
            line = self.serial.readline().decode("utf-8", errors="replace").strip()
            if line:
                print(f"[ARD RX] {line}")

    def set_arm(self, direction: int):
        direction = max(-1, min(1, direction))
        if direction != self._last_arm:
            self.send(f"ARM:{direction}")
            self._last_arm = direction

    def set_wrist(self, direction: int):
        direction = max(-1, min(1, direction))
        if direction != self._last_wrist:
            self.send(f"WRIST:{direction}")
            self._last_wrist = direction

    def set_arm_limits(self, min_us: int, max_us: int):
        min_us = max(500, min(2500, int(min_us)))
        max_us = max(500, min(2500, int(max_us)))
        if min_us >= max_us:
            raise ValueError(f"Arm min_us ({min_us}) must be less than max_us ({max_us})")
        self.send(f"ARM_LIMITS:{min_us},{max_us}")

    def set_wrist_limits(self, min_us: int, max_us: int):
        min_us = max(500, min(2500, int(min_us)))
        max_us = max(500, min(2500, int(max_us)))
        if min_us >= max_us:
            raise ValueError(f"Wrist min_us ({min_us}) must be less than max_us ({max_us})")
        self.send(f"WRIST_LIMITS:{min_us},{max_us}")

    def set_led(self, r: int, g: int, b: int):
        rgb = (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))
        if rgb != self._last_led:
            self.send(f"LED:{rgb[0]},{rgb[1]},{rgb[2]}")
            self._last_led = rgb

    def set_led_pulse(self, r: int, g: int, b: int):
        rgb = (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))
        state = ("PULSE", rgb)
        if state != self._last_led:
            self.send(f"PULSE:{rgb[0]},{rgb[1]},{rgb[2]}")
            self._last_led = state

    def close(self):
        if self.serial.is_open:
            self.set_arm(0)
            self.set_wrist(0)
            self.serial.close()