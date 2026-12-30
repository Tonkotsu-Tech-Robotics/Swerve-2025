import pygame
from enum import Enum

class XboxMapping:
    # Xbox Series X Controller mapping (verified on Raspberry Pi)
    LEFT_X = 0
    LEFT_Y = 1
    RIGHT_X = 2
    RIGHT_Y = 3
    LEFT_TRIGGER = 4
    RIGHT_TRIGGER = 5

    BUTTON_A = 0
    BUTTON_B = 1
    BUTTON_X = 2
    BUTTON_Y = 3
    BUTTON_LB = 4
    BUTTON_RB = 5
    BUTTON_BACK = 6
    BUTTON_START = 7
    BUTTON_LEFT_STICK = 8
    BUTTON_RIGHT_STICK = 9
    BUTTON_SHARE = 15  # Share / Upload button on Xbox Series X (verify on Pi)

    DPAD_HAT = 0
    BUTTON_DPAD_UP = 11
    BUTTON_DPAD_DOWN = 12
    BUTTON_DPAD_LEFT = 13
    BUTTON_DPAD_RIGHT = 14
    DPAD_NEUTRAL = (0, 0)
    DPAD_UP = (0, 1)
    DPAD_DOWN = (0, -1)
    DPAD_LEFT = (-1, 0)
    DPAD_RIGHT = (1, 0)
    DPAD_UP_LEFT = (-1, 1)
    DPAD_UP_RIGHT = (1, 1)
    DPAD_DOWN_LEFT = (-1, -1)
    DPAD_DOWN_RIGHT = (1, -1)

class Controller:
    """
    Controller abstraction for gamepad/joystick using pygame.

    Axis and button mappings are provided as named constants for intuitive use:

    Axes:
        LEFT_X, LEFT_Y: Left joystick horizontal/vertical
        RIGHT_X, RIGHT_Y: Right joystick horizontal/vertical

    Buttons:
        BUTTON_A, BUTTON_B, BUTTON_X, BUTTON_Y, etc.

    Example usage:
        controller = Controller()
        x = controller.get_axis(Controller.LEFT_X)
        if controller.get_button(Controller.BUTTON_A):
            ...
    """

    def __init__(self):
        pygame.init()
        self.joystick = None
        self._initialize_joystick()

    def _initialize_joystick(self):
        if pygame.joystick.get_count() > 0:
            self.joystick = pygame.joystick.Joystick(0)
            self.joystick.init()
            try:
                self.joystick.rumble(0, 0, 1000)
            except Exception:
                pass
            print(
                f"Joystick initialized: {self.joystick.get_name()} "
                f"(axes={self.joystick.get_numaxes()}, buttons={self.joystick.get_numbuttons()}, hats={self.joystick.get_numhats()})"
            )
        else:
            print("No joystick found.")

    def get_axis(self, axis):
        """Get the value of the specified axis (use named constants)."""
        if self.joystick:
            pygame.event.pump()  # Ensure state is updated
            return self.joystick.get_axis(axis)
        return 0.0

    def get_button(self, button):
        """Get the state of the specified button (use named constants)."""
        if self.joystick:
            pygame.event.pump()
            return self.joystick.get_button(button)
        return False

    def get_hat(self, hat=XboxMapping.DPAD_HAT) -> tuple[int, int]:
        """Get the (x, y) state of the specified hat (D-pad). x: -1 left/+1 right, y: -1 down/+1 up."""
        if self.joystick and self.joystick.get_numhats() > hat:
            pygame.event.pump()
            return self.joystick.get_hat(hat)
        return XboxMapping.DPAD_NEUTRAL

    def get_dpad(self) -> tuple[int, int]:
        """Get the current D-pad (x, y) tuple (uses hat 0 if available, else D-pad buttons)."""
        if not self.joystick:
            return XboxMapping.DPAD_NEUTRAL
        if self.joystick.get_numhats() > XboxMapping.DPAD_HAT:
            return self.get_hat(XboxMapping.DPAD_HAT)

        pygame.event.pump()
        num_buttons = self.joystick.get_numbuttons()
        def _btn(idx: int) -> bool:
            return idx < num_buttons and bool(self.joystick.get_button(idx))

        dx = int(_btn(XboxMapping.BUTTON_DPAD_RIGHT)) - int(_btn(XboxMapping.BUTTON_DPAD_LEFT))
        dy = int(_btn(XboxMapping.BUTTON_DPAD_UP)) - int(_btn(XboxMapping.BUTTON_DPAD_DOWN))
        return (dx, dy)

    def get_dpad_direction(self, direction: tuple[int, int]) -> bool:
        """Check whether a D-pad direction is pressed (works with diagonals too)."""
        hx, hy = self.get_dpad()
        dx, dy = direction
        if dx == 0 and dy == 0:
            return hx == 0 and hy == 0
        return (dx == 0 or hx == dx) and (dy == 0 or hy == dy)