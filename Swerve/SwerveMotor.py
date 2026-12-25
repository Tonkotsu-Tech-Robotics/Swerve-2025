import moteus
from moteus.moteus import Result
import moteus_pi3hat
import math

"""
A swerve motor class

Defines all the functions required to execute motor commands using the moteus library.
"""
class SwerveMotor:
    def __init__(self,
                 id: int,
                 transport: moteus_pi3hat.Pi3HatRouter,
                 accel_limit: float=20.0,
                 velocity_limit: float=20.0,
                 watchdog_timeout: float=0.5):
        """
        Constructs a swerve motor instance.

        :param id (int): Moteus controller ID (set in the UI).
        :param transport (Pi3HatRouter): Transport object.
        :param accel_limit (float): Acceleration limit in rev/s².
        :param velocity_limit (float): Velocity limit in rev/s.
        :param watchdog_timeout (float): Timeout before function stops running (if you don't know how this param works, better not touch it).
        """

        self.controller = moteus.Controller(id=id, transport=transport)
        self.id = id

        # Reset the velocity and position when creating a new motor
        self._position: float = 0.0
        self._velocity: float = 0.0

        # Latest command to push to the executor upstream
        self.runCmd = self.controller.make_query()

        # Set the local properties to be accessible from within the class.
        self.accel_limit = accel_limit
        self.velocity_limit = velocity_limit
        self.watchdog_timeout = watchdog_timeout

    def set_target_position(self, pos: float, vel: float, **kwargs) -> bool:
        """
        Sets the position of a motor (can be any value, NaN disables specific position)
        
        :param pos (float): The target position to go to, in motor revolutions
        :param vel (float): The target velocity to go to, in motor revolutions/second
        :param **kwargs (any): Additional arguments to put into the position command, check the moteus documentation for more details (https://mjbots.github.io/moteus/reference/python/)
        """
        try:
            
            if not isinstance(vel, (int, float)):
                print("Target velocity is not a valid float/int type")
                if not self.stop():
                    print("Failed to stop")
                return False

            if not isinstance(pos, (int, float)):
                print("Target position is not a valid float/int type")
                if not self.stop():
                    print("Failed to stop")
                return False

            if abs(vel) > self.velocity_limit:
                print("Velocity is set higher than the velocity limit. Either change the velocity limit (not recommended) or reduce the current set velocity.")
                if not self.stop():
                    print("Failed to stop")
                return False

            self.runCmd = self.controller.make_position(
                position=pos,
                velocity=vel,
                velocity_limit=self.velocity_limit,
                accel_limit=self.accel_limit,
                watchdog_timeout=self.watchdog_timeout,
                query=True,
                **kwargs
            )

            return True
        except:
            print("An error occurred while setting target position.")
            if not self.stop():
                print("Failed to stop")
            return False

    def stop(self) -> bool:
        """
        Stops the motor and releases it from holding a position
        """
        try:
            self.runCmd = self.controller.make_stop(query=True)
            return True
        except:
            return False

    def read_command(self):
        """
        Returns the queued command in self.runCmd and returns to a waiting state for the next command 
        """
        cmd = self.runCmd

        # Resets the runCmd to a waiting state
        self.runCmd = self.controller.make_query()

        return cmd
    
    def apply_result(self, result: Result):
        """Store telemetry returned from the drive's transport cycle."""
        vals = result.values
        if moteus.Register.POSITION in vals:
            self._position = vals[moteus.Register.POSITION]
        if moteus.Register.VELOCITY in vals:
            self._velocity = vals[moteus.Register.VELOCITY]

    async def configure_limits(self, max_current_A: float, max_power_W: float, save: bool = False):
        """
        Sets limits for maximum controller power at runtime
        """
        # no idea if this will work i just copied and pasted this from online :p
        stream = moteus.Stream(self.controller, verbose=True)
        await stream.flush_read()
        await stream.write_message(b"tel stop")
        await stream.flush_read()

        await stream.command(f"conf set servo.max_current_A {max_current_A}".encode("utf8"))
        await stream.command(f"conf set servo.max_power_W {max_power_W}".encode("utf8"))

        if save:
            await stream.command(b"conf write")
            
    @property
    def position(self):
        return self._position

    @property
    def velocity(self):
        return self._velocity