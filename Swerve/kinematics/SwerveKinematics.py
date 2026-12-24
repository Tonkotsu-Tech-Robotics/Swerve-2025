from Swerve.SwerveModule import SwerveModule
from wpimath import (
  Pose2d, Rotation2d, SwerveDrive4Kinematics, SwerveDrive4Odometry, Translation2d)


# Pure software calculations, there should be no hardware related calls in here
class SwerveKinematics:
    def __init__(self, enc_pos: dict[str, tuple[float, float]]):
        self.module_positions = module_positions