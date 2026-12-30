import math
import moteus_pi3hat
import Utils.Constants as Constants
from Swerve.SwerveModule import SwerveModule
from wpimath.kinematics import SwerveModuleState

# Conversion factors for moteus - WPILib compatibility
def revolutionsToRadians(module: SwerveModule) -> float:
    adjusted_pos = module.steer.position - module.config.steer_offset_rev
    rad = (adjusted_pos / Constants.STEER_MOTOR_GEAR_RATIO) * (2 * math.pi)
    if module.config.steer_inverted:
        return -rad
    return rad
  
def radianstoRevolutions(state: SwerveModuleState, module: SwerveModule) -> float:
    target_rad = -state.angle.radians() if module.config.steer_inverted else state.angle.radians()
    offset = module.config.steer_offset_rev

    base_target_rev = (target_rad / (2 * math.pi)) * Constants.STEER_MOTOR_GEAR_RATIO + offset

    # rounds to the nearest wheel turn so moteus wraps cleanly.
    turns = round((module.steer.position - base_target_rev) / Constants.STEER_MOTOR_GEAR_RATIO)
    return base_target_rev + turns * Constants.STEER_MOTOR_GEAR_RATIO

def velocityToRevolutions(state: SwerveModuleState):
    rotationalSpeed = state.speed / (math.pi * Constants.WHEEL_DIAMETER)
    return rotationalSpeed * Constants.DRIVE_MOTOR_GEAR_RATIO
  
def getPolarFromControllerCartesian(x: float, y: float, deadband: float | None = None) -> tuple:
    """
    Utility function for returning cartesian coordinates in polar form
    
    Parameters:
        x (float) - X coordinate on the cartesian plane
        y (float) - Y coordinate on the cartesian plane
        deadband (float | None) - Deadband radius; defaults to Constants.ROTATION_DEADBAND
    
    Returns:
        [radius, radian] (tuple) - Corresponds to polar measurements
    """
    
    # Comes from x^2 + y^2 = r^2
    try:
        # This function is for the controller, and pygame returns stuff so that up is negative.
        # This is to return y to the standard up is + convention.
        y = -y
        
        radius = math.hypot(x, y)
        # Comes from r = arctan(y/x)
        radian = math.atan2(-x, y)
        
        threshold = Constants.ROTATION_DEADBAND if deadband is None else deadband
        if radius < threshold:
            radius = 0.0
            radian = 0.0
            
        # safety check
        radius = min(radius, 1.0)
        
        # Radius is returned from [0, 1]
        # Radians are returned from [-pi, pi]
        return radius, radian
    except:
        print("Gave invalid arguments to cartesianToPolar util function")
        return 0, 0

def scaleRadtoMaxVel(radius: float) -> float:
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