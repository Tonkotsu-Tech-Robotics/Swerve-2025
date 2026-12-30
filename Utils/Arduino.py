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
        self.serial.write(f"{message}\n".encode("utf-8"))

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