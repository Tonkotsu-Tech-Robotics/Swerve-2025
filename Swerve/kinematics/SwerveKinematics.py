from Swerve.SwerveModule import SwerveModule
from wpimath.geometry import Translation2d, Rotation2d
from wpimath.kinematics import SwerveDrive4Kinematics, ChassisSpeeds, SwerveModuleState
import Utils.Constants as Constants

# Pure software calculations, there should be no hardware related calls in here
class SwerveKinematics:
  def __init__(self):
      self.kinematics = SwerveDrive4Kinematics(
          Constants.FRONT_LEFT,
          Constants.FRONT_RIGHT,
          Constants.BACK_RIGHT,
          Constants.BACK_LEFT
      )

      self.maxSpeed = Constants.MAX_SPEED