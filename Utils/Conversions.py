import Utils.Constants as Constants
import math

def getPolarFromControllerCartesian(x: float, y: float) -> list:
    """
    Utility function for returning cartesian coordinates in polar form
    
    Parameters:
        x (float) - X coordinate on the cartesian plane
        y (float) - Y coordinate on the cartesian plane
    
    Returns:
        [radius, radian] (list) - Corresponds to polar measurements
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
        return [radius, radian]
    except:
        print("Gave invalid arguments to cartesianToPolar util function")
        return [0, 0]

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