from Swerve.SwerveMotor import SwerveMotor
from Utils.kinematics.ModuleConfig import ModuleConfig
from Utils.Constants import DRIVE_MOTOR_GEAR_RATIO, WHEEL_DIAMETER


class SwerveModule:
    def __init__(self, drive: SwerveMotor, steer: SwerveMotor, config: ModuleConfig):
        self.drive = drive
        self.steer = steer
        self.config = config
        self.module = (drive, steer)
        self.drive_enabled = True
        self.steer_enabled = True

    @property
    def active_motors(self) -> tuple[SwerveMotor, ...]:
        motors = []
        if self.drive_enabled:
            motors.append(self.drive)
        if self.steer_enabled:
            motors.append(self.steer)
        return tuple(motors)

    def set_state(self, steer_pos: float, drive_vel: float):
        """
        Sets the state of each enabled motor given a position for the steer motor (what angle the wheel is at) and drive velocity (how fast the motor is actually moving)
        
        :param steer_pos (float) A position target for the steer motor representative of the current rotation of the wheel base
        :param drive_vel (float) A velocity target for the drive motor on what speed the wheel should be spinning at
        """
        if self.config.drive_inverted:
            drive_vel = -drive_vel
        
        if self.steer_enabled:
            self.steer.set_target_position(pos=steer_pos, vel=0.0) # Change velocity later, just a magic number for rn
        if self.drive_enabled:
            self.drive.set_target_position(pos=float("nan"), vel=drive_vel)

    def command_list(self) -> list:
        """
        Creates a list of make_command instances (basically queued commands).
        Makes it easier for upstream to parse (hopefully)
        """
        return [m.read_command() for m in self.active_motors]