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
                 watchdog_timeout: float=0.5,
                 maximum_torque: float | None = None,
                 kp_scale: float | None = None,
                 kd_scale: float | None = None,
                 ilimit_scale: float | None = None):
        """
        Constructs a swerve motor instance.

        :param id (int): Moteus controller ID (set in the UI).
        :param transport (Pi3HatRouter): Transport object.
        :param accel_limit (float): Acceleration limit in rev/s².
        :param velocity_limit (float): Velocity limit in rev/s.
        :param watchdog_timeout (float): Timeout before function stops running (if you don't know how this param works, better not touch it).
        :param maximum_torque (float | None): Per-command torque ceiling in N·m.
        :param kp_scale (float | None): Per-command Kp gain multiplier.
        :param kd_scale (float | None): Per-command Kd gain multiplier.
        :param ilimit_scale (float | None): Per-command integrator limit multiplier.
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
        self.maximum_torque = maximum_torque
        self.kp_scale = kp_scale
        self.kd_scale = kd_scale
        self.ilimit_scale = ilimit_scale
        self._vel_clamped = False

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
                if abs(vel) > self.velocity_limit + 1e-6 and not self._vel_clamped:
                    print(
                        f"Motor {self.id}: target velocity {vel:.2f} rev/s exceeds limit "
                        f"{self.velocity_limit:.2f} rev/s; clamping."
                    )
                    self._vel_clamped = True
                vel = math.copysign(self.velocity_limit, vel)
            else:
                self._vel_clamped = False

            cmd_kwargs = {}
            if self.maximum_torque is not None:
                cmd_kwargs["maximum_torque"] = self.maximum_torque
            if self.kp_scale is not None:
                cmd_kwargs["kp_scale"] = self.kp_scale
            if self.kd_scale is not None:
                cmd_kwargs["kd_scale"] = self.kd_scale
            if self.ilimit_scale is not None:
                cmd_kwargs["ilimit_scale"] = self.ilimit_scale
            cmd_kwargs.update(kwargs)

            self.runCmd = self.controller.make_position(
                position=pos,
                velocity=vel,
                velocity_limit=self.velocity_limit,
                accel_limit=self.accel_limit,
                watchdog_timeout=self.watchdog_timeout,
                query=True,
                **cmd_kwargs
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

    async def configure_limits(
        self,
        max_current: float = 2,
        max_power: float = 300,
        min_voltage: float | None = None,
        max_voltage: float | None = None,
        max_velocity: float | None = 20,
        default_velocity_limit: float | None = None,
        default_accel_limit: float | None = None,
        max_position_slip: float | None = None,
        max_velocity_slip: float | None = None,
        throttle_temp: float | None = 50,
        fault_temp: float | None = 60,
        motor_derate_temp: float | None = None,
        motor_fault_temp: float | None = None,
        continuous_rotation: bool = True,
        save: bool = False,
    ):
        """
        Sets limits for maximum controller power at runtime
        
        Parameters:
            - max_current = 2 (float) - Maximum current draw for each motor (A).
            - max_power = 300 (float) - Maximum power draw before fault (W).
            - min_voltage = None - Under-voltage fault threshold (V).
            - max_voltage = None - Over-voltage fault threshold (V).
            - max_velocity = 20 - Max velocity for the motor (rev/s). Also updates self.velocity_limit.
            - default_velocity_limit = None - Fallback trajectory velocity limit (rev/s).
            - default_accel_limit = None - Fallback trajectory accel limit (rev/s^2).
            - max_position_slip = None - Max position error slip in velocity mode (rev).
            - max_velocity_slip = None - Max velocity slip in velocity mode (rev/s).
            - throttle_temp = 50 - Board temperature to start throttling current (°C).
            - fault_temp = 60 - Board temperature to shut off torque output (°C).
            - motor_derate_temp = None - External motor thermistor derate temp (°C).
            - motor_fault_temp = None - External motor thermistor fault temp (°C).
            - continuous_rotation = True - Sets servopos min and max to NaN.
            - save = False (bool) - Permanently save values onto flash. Keep False unless actually changing saved values.
        """
        # no idea if this will work i just copied and pasted this from online :p
        stream = moteus.Stream(self.controller, verbose=True)
        await stream.flush_read()
        await stream.write_message(b"tel stop")
        await stream.flush_read()
        
        params = {
            "servo.max_current_A": max_current,
            "servo.max_power_W": max_power,
        }
        if min_voltage is not None:
            params["servo.min_voltage"] = min_voltage

        if max_voltage is not None:
            params["servo.max_voltage"] = max_voltage
            
        if max_velocity is not None:
            params["servo.max_velocity"] = max_velocity
            self.velocity_limit = float(max_velocity)

        if default_velocity_limit is not None:
            params["servo.default_velocity_limit"] = default_velocity_limit

        if default_accel_limit is not None:
            params["servo.default_accel_limit"] = default_accel_limit

        if max_position_slip is not None:
            params["servo.max_position_slip"] = max_position_slip

        if max_velocity_slip is not None:
            params["servo.max_velocity_slip"] = max_velocity_slip
            
        if fault_temp is not None:
            params["servo.fault_temperature"] = fault_temp
            if throttle_temp is not None:
                if fault_temp < throttle_temp:
                    print("Fault temperature is lower than throttle temperature, setting fault temperature to throttle temperature.")
                    fault_temp = throttle_temp
                    params["servo.fault_temperature"] = fault_temp
            
                params["servo.temperature_margin"] = fault_temp - throttle_temp

        if motor_derate_temp is not None or motor_fault_temp is not None:
            params["servo.enable_motor_temperature"] = 1
            if motor_derate_temp is not None:
                params["servo.motor_derate_temperature"] = motor_derate_temp
            if motor_fault_temp is not None:
                params["servo.motor_fault_temperature"] = motor_fault_temp
                
        if continuous_rotation:
            params["servopos.position_min"] = math.nan
            params["servopos.position_max"] = math.nan
            
        for key, value in params.items():
            await stream.command(f"conf set {key} {value}".encode("utf8"))

        if save:
            await stream.command(b"conf write")

        print(f"  Verified motor {self.id}:")
        for key in params:
            reply = await stream.command(f"conf get {key}".encode("utf8"), allow_any_response=True)
            print(f"    {key} = {reply.decode('utf8').strip()}")

    @property
    def position(self):
        return self._position

    @property
    def velocity(self):
        return self._velocity