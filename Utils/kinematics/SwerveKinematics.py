import moteus_pi3hat
from Swerve.SwerveModule import SwerveModule
from wpimath.geometry import Translation2d, Rotation2d
from wpimath.kinematics import SwerveDrive4Kinematics, ChassisSpeeds, SwerveModuleState
import Utils.Constants as Constants
import math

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
      self.yaw_offset = None
      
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
  
  # Conversion factors for moteus - WPILib compatibility
  def revolutionsToRadians(self, module: SwerveModule) -> float:
    adjusted_pos = module.steer.position - module.config.steer_offset_rev
    return (adjusted_pos / Constants.STEER_MOTOR_GEAR_RATIO) * (2 * math.pi)
  
  def radianstoRevolutions(self, state: SwerveModuleState, module: SwerveModule):
    revolutions = state.angle.radians() / (2 * math.pi)
    return revolutions * Constants.STEER_MOTOR_GEAR_RATIO + module.config.steer_offset_rev

  def velocityToRevolutions(self, state: SwerveModuleState):
    rotationalSpeed = state.speed / (math.pi * Constants.WHEEL_DIAMETER)
    return rotationalSpeed * Constants.DRIVE_MOTOR_GEAR_RATIO
  
  def getPolarFromControllerCartesian(self, x: float, y: float) -> tuple:
    """
    Utility function for returning cartesian coordinates in polar form
    
    Parameters:
        x (float) - X coordinate on the cartesian plane
        y (float) - Y coordinate on the cartesian plane
    
    Returns:
        [radius, radian] (tuple) - Corresponds to polar measurements
    """
    
    # Comes from x^2 + y^2 = r^2
    try:
        # This function is for the controller, and pygame returns stuff so that up is negative.
        # This is to return y to the standard up is + convention.
        y = -y
        
        radius = math.hypot(x, y)
        
        if radius < Constants.CONTROLLER_DEADBAND:
            radius = 0.0
            
        # safety check
        radius = min(radius, 1.0)
        
        # Comes from r = arctan(y/x)
        radian = math.atan2(y, x)
        
        # Radius is returned from [0, 1]
        # Radians are returned from [-pi, pi]
        return radius, radian
    except:
        print("Gave invalid arguments to cartesianToPolar util function")
        return 0, 0

  def scaleRadtoMaxVel(self, radius: float) -> float:
      """
      Converts a controller's bounded range of -1 to 1 into m/s of the max speed
      Linear relationship, code it urself if you want cosine or sine easing.
      This only works if you already have it in polar first, where the cooredinates are from 0 to 1
      
      Parameters:
          radius (float) - The radius in controller scope, must be in polar.
          
      Returns:
          velocity (float) - The velocity relative to the controller scope scaled to the max velocity (m/s) 
      """
      return Constants.MAX_SPEED * radius