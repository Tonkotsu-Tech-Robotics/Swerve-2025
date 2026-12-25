import math
from wpimath.geometry import Translation2d
import wpimath.kinematics

# === Drivetrain / Module Constants ===

DRIVE_MOTOR_GEAR_RATIO = 1 / 4.5 # 4.5:1 gear ratio
STEER_MOTOR_GEAR_RATIO = 32 / 7 # 7:32 / 14:64 gear ratio
WHEEL_DIAMETER = 0.075 # 7.5 cm = 0.075 m

ROBOT_WIDTH = 0.29 # 29 cm = 0.29 m 
SWERVE_MODULE_OFFSET = ROBOT_WIDTH / 2.0

MAX_SPEED = 5.0 # in m/s
MAX_ANGULAR_SPEED = 5.0 # in rad/s

FRONT_LEFT = Translation2d(SWERVE_MODULE_OFFSET, SWERVE_MODULE_OFFSET)
FRONT_RIGHT = Translation2d(SWERVE_MODULE_OFFSET, -SWERVE_MODULE_OFFSET)
BACK_LEFT = Translation2d(-SWERVE_MODULE_OFFSET, SWERVE_MODULE_OFFSET)
BACK_RIGHT = Translation2d(-SWERVE_MODULE_OFFSET, -SWERVE_MODULE_OFFSET)

CONTROLLER_DEADBAND = 0.1 # 0.1 represents the distance to the edge of the controller, which isn't perfect but works since pygame returns the value in cartesian coordinates from [-1, 1]