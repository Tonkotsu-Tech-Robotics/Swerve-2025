import math
from wpimath.geometry import Translation2d
import wpimath.kinematics

# === Drivetrain / Module Constants ===

DRIVE_MOTOR_GEAR_RATIO = 4.7 # 4.5:1 gear ratio
STEER_MOTOR_GEAR_RATIO = 62 / 18 # 7:32 / 14:64 gear ratio
WHEEL_DIAMETER = 0.075 # 7.5 cm = 0.075 m

ROBOT_WIDTH = 0.287 # 29 cm = 0.29 m 
SWERVE_MODULE_OFFSET = ROBOT_WIDTH / 2.0

MAX_SPEED = 0.5 # in m/s
MAX_ANGULAR_SPEED = 2 # in rad/s
MAX_LINEAR_ACCEL = None  # Slew rate limit for translation (m/s^2); None disables
MAX_ANGULAR_ACCEL = None # Slew rate limit for rotation (rad/s^2); None disables

# === Shared Motor / Controller Safety Limits ===
MOTOR_MIN_VOLTAGE_V = None         # Under-voltage fault threshold (V); None leaves controller setting unchanged
MOTOR_MAX_VOLTAGE_V = None         # Over-voltage fault threshold (V); None leaves controller setting unchanged
MOTOR_WATCHDOG_TIMEOUT_S = 0.5     # Command watchdog timeout (s)
MOTOR_THROTTLE_TEMP_C = 50.0       # Controller board temp to start throttling current (°C)
MOTOR_FAULT_TEMP_C = 60.0          # Controller board temp to cut off torque (°C)
MOTOR_DERATE_TEMP_C = None         # External motor thermistor derate temp (°C); None leaves disabled
MOTOR_WINDING_FAULT_TEMP_C = None  # External motor thermistor fault temp (°C); None leaves disabled
MOTOR_CONTINUOUS_ROTATION = True   # Sets servopos min/max to NaN for continuous rotation
SAVE_MOTOR_LIMITS_TO_FLASH = False # Keep False unless permanently updating moteus flash

# === Drive Motor Limits ===
DRIVE_MAX_CURRENT_A = 4.0            # Maximum phase current (A)
DRIVE_MAX_POWER_W = 300.0            # Maximum power draw before fault (W)
DRIVE_MAX_VELOCITY_REV_S = 40.0       # Max motor velocity (rev/s); 3 rev/s ≈ 0.15 m/s, ~10 rev/s ≈ 0.5 m/s
DRIVE_ACCEL_LIMIT_REV_S2 = 20.0      # Max motor acceleration (rev/s^2)
DRIVE_DEFAULT_VELOCITY_LIMIT = None  # Firmware fallback velocity limit (rev/s); None leaves unchanged
DRIVE_DEFAULT_ACCEL_LIMIT = None     # Firmware fallback accel limit (rev/s^2); None leaves unchanged
DRIVE_MAX_POSITION_SLIP = None       # Anti-windup max position slip in velocity mode (rev); e.g. 0.5
DRIVE_MAX_VELOCITY_SLIP = None       # Anti-windup max velocity slip in velocity mode (rev/s); e.g. 2.0
DRIVE_MAX_TORQUE_NM = 1.5           # Per-command torque ceiling (N·m); None leaves unlimited
DRIVE_KP_SCALE = None                # Per-command Kp multiplier; None uses controller default
DRIVE_KD_SCALE = None                # Per-command Kd multiplier; None uses controller default
DRIVE_ILIMIT_SCALE = None            # Per-command integrator limit multiplier; None uses controller default

# === Steer Motor Limits ===
STEER_MAX_CURRENT_A = 4.0            # Maximum phase current (A)
STEER_MAX_POWER_W = 300.0            # Maximum power draw before fault (W)
STEER_MAX_VELOCITY_REV_S = 40.0       # Max motor velocity (rev/s)
STEER_ACCEL_LIMIT_REV_S2 = 20.0      # Max motor acceleration (rev/s^2)
STEER_DEFAULT_VELOCITY_LIMIT = None  # Firmware fallback velocity limit (rev/s); None leaves unchanged
STEER_DEFAULT_ACCEL_LIMIT = None     # Firmware fallback accel limit (rev/s^2); None leaves unchanged
STEER_MAX_TORQUE_NM = 1.5           # Per-command torque ceiling (N·m); None leaves unlimited
STEER_KP_SCALE = None                # Per-command Kp multiplier; None uses controller default
STEER_KD_SCALE = None                # Per-command Kd multiplier; None uses controller default
STEER_ILIMIT_SCALE = None            # Per-command integrator limit multiplier; None uses controller default

FRONT_LEFT = Translation2d(SWERVE_MODULE_OFFSET, SWERVE_MODULE_OFFSET)
FRONT_RIGHT = Translation2d(SWERVE_MODULE_OFFSET, -SWERVE_MODULE_OFFSET)
BACK_LEFT = Translation2d(-SWERVE_MODULE_OFFSET, SWERVE_MODULE_OFFSET)
BACK_RIGHT = Translation2d(-SWERVE_MODULE_OFFSET, -SWERVE_MODULE_OFFSET)

# === Heading PID ===
HEADING_KP = 4.0
HEADING_KI = 0.0
HEADING_KD = 0.1

# === Controller / Loop Tuning ===
TRANSLATION_DEADBAND = 0.1 # Left stick deadband in [0, 1]
ROTATION_DEADBAND = 0.1    # Right stick deadband in [0, 1]
CONTROLLER_DEADBAND = TRANSLATION_DEADBAND # Kept for backwards compatibility
LOOP_DT_S = 0.02           # Target control loop period (s), ~50 Hz
MAX_DT_S = 0.1             # Clamp max dt passed to discretize / slew limiter (s)

# === Debug ===
DEBUG_TELEMETRY = False            # Set False to disable periodic telemetry prints
DEBUG_TELEMETRY_INTERVAL_S = 0.5  # Seconds between telemetry snapshots

# === Arduino Servo Limits (microseconds, clamped to [500, 2500] on Arduino) ===
ARM_SERVO_MIN_US = 500
ARM_SERVO_MAX_US = 2000
WRIST_SERVO_MIN_US = 500
WRIST_SERVO_MAX_US = 1500