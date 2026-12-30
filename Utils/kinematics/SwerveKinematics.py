

from wpimath.geometry import Rotation2d
from wpimath.kinematics import SwerveDrive4Kinematics, ChassisSpeeds, SwerveModuleState
import Utils.Constants as Constants
import math

# Pure software calculations, there should be no hardware related calls in here
class SwerveKinematics:
  def __init__(self, max_speed: float | None = None):
      self.kinematics = SwerveDrive4Kinematics(
          Constants.FRONT_LEFT,
          Constants.FRONT_RIGHT,
          Constants.BACK_RIGHT,
          Constants.BACK_LEFT
      )

      self.maxSpeed = Constants.MAX_SPEED if max_speed is None else max_speed
      
  def swerveModuleStates(
    self,
    velocity_x: float,
    velocity_y: float,
    angular_velocity: float,
    # current angle for each module, relative to 0 pos
    current_angle_radians: list[float],
    # current angle on a theoretical playing field, relative to 0
    # for field oriented
    heading_radians: float | None = None,
    deltatime: float | None = None
  ) -> list[SwerveModuleState]:
    if heading_radians is not None:
      speeds = ChassisSpeeds.fromFieldRelativeSpeeds(
        velocity_x, velocity_y, angular_velocity, Rotation2d(heading_radians)
      )
    else:
      # Make sure to have a fallback if not given certain vals (forgot abt this)
      speeds = ChassisSpeeds(velocity_x, velocity_y, angular_velocity)
    
    # set a consistent interval between last known position/command execution and the next one
    if deltatime is not None:
      speeds = ChassisSpeeds.discretize(speeds, deltatime)
    
    states = self.kinematics.toSwerveModuleStates(speeds)
    states = list(SwerveDrive4Kinematics.desaturateWheelSpeeds(states, self.maxSpeed))

    for i in range(len(states)):
        current = Rotation2d(current_angle_radians[i])
        # smoothen out transition from 180 to -180 or vice-versa, due to differences in how modulus does things
        states[i].optimize(current)
        states[i].cosineScale(current)

    return states
  
