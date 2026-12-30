import serial
import time

PORT = ""
BAUD = 115200

class ArduinoController:
    def __init__(self, port: str = PORT, baud: int = BAUD):
        self.serial = serial.Serial(port, baud, timeout=1)
        time.sleep(2)
        self.serial.reset_input_buffer()