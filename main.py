import asyncio
import math
import time
import moteus_pi3hat
from Swerve.SwerveDrive import SwerveDrive
from Swerve.SwerveModule import SwerveModule
from Swerve.SwerveMotor import SwerveMotor
from Utils.kinematics.ModuleConfig import ModuleConfig
from Utils.kinematics.SwerveKinematics import SwerveKinematics
from Utils.Controller import Controller, XboxMapping
from wpimath.controller import PIDController
import Utils.Constants as Constants
import Utils.Conversions as Conversions
from Utils.MotorChecks import detect_active_modules
from Utils.Arduino import ArduinoController

def _slew_limit(current: float, target: float, max_rate: float | None, dt: float) -> float:
    if max_rate is None:
        return target
    max_delta = max_rate * dt
    delta = target - current
    if abs(delta) <= max_delta:
        return target
    return current + math.copysign(max_delta, delta)

async def main():
    sw_drive: SwerveDrive | None = None
    arduino: ArduinoController | None = None
    yaw_offset = None
    
    try:
        transport = moteus_pi3hat.Pi3HatRouter(
            mounting_deg={
                'roll': 180,
                'pitch': 0,
                'yaw': 0
            },
            # The bus numbers literally corresponds to the physical CAN ports on the pi3hat
            servo_bus_map={
                1: [11, 12], # Bus 1, Motor ids 11 and 12
                2: [13, 14], # Bus 2, Motor ids 13 and 14
                3: [15, 16], # Bus 3, Motor ids 15 and 16
                4: [17, 18],  # Bus 4, Motor ids 17 and 18
            }
        )

        drive_motor_kwargs = dict(
            accel_limit=Constants.DRIVE_ACCEL_LIMIT_REV_S2,
            velocity_limit=Constants.DRIVE_MAX_VELOCITY_REV_S,
            watchdog_timeout=Constants.MOTOR_WATCHDOG_TIMEOUT_S,
            maximum_torque=Constants.DRIVE_MAX_TORQUE_NM,
            kp_scale=Constants.DRIVE_KP_SCALE,
            kd_scale=Constants.DRIVE_KD_SCALE,
            ilimit_scale=Constants.DRIVE_ILIMIT_SCALE,
        )
        steer_motor_kwargs = dict(
            accel_limit=Constants.STEER_ACCEL_LIMIT_REV_S2,
            velocity_limit=Constants.STEER_MAX_VELOCITY_REV_S,
            watchdog_timeout=Constants.MOTOR_WATCHDOG_TIMEOUT_S,
            maximum_torque=Constants.STEER_MAX_TORQUE_NM,
            kp_scale=Constants.STEER_KP_SCALE,
            kd_scale=Constants.STEER_KD_SCALE,
            ilimit_scale=Constants.STEER_ILIMIT_SCALE,
        )

        front_left = SwerveModule(
            drive=SwerveMotor(11, transport, **drive_motor_kwargs),
            steer=SwerveMotor(12, transport, **steer_motor_kwargs),
            config=ModuleConfig(
                name="FL",
                steer_offset_rev=0.312729,
                drive_inverted=False,
                steer_inverted=True,
            )
        )

        front_right = SwerveModule(
            drive=SwerveMotor(13, transport, **drive_motor_kwargs),
            steer=SwerveMotor(14, transport, **steer_motor_kwargs),
            config=ModuleConfig(
                name="FR",
                steer_offset_rev=0.134552,
                drive_inverted=False,
                steer_inverted=True,
            )
        )

        back_right = SwerveModule(
            drive=SwerveMotor(15, transport, **drive_motor_kwargs),
            steer=SwerveMotor(16, transport, **steer_motor_kwargs),
            config=ModuleConfig(
                name="BR",
                steer_offset_rev=0.378342,
                drive_inverted=False,
                steer_inverted=True,
            )
        )

        back_left = SwerveModule(
            drive=SwerveMotor(17, transport, **drive_motor_kwargs),
            steer=SwerveMotor(18, transport, **steer_motor_kwargs),
            config=ModuleConfig(
                name="BL",
                steer_offset_rev=0.348053,
                drive_inverted=False,
                steer_inverted=True,
            )
        )

        all_modules = [front_left, front_right, back_right, back_left]
        active_entries = await detect_active_modules(all_modules, transport)
        if not active_entries:
            print("No active swerve motors detected. Exiting.")
            return

        sw_drive = SwerveDrive(
            [module for _, module in active_entries],
            transport
        )
        
        print("Configuring current and power limits...")
        for module in sw_drive.modules:
            if module.drive_enabled:
                print(f"  Configuring {module.config.name} drive motor {module.drive.id}...")
                await module.drive.configure_limits(
                    max_current=Constants.DRIVE_MAX_CURRENT_A,
                    max_power=Constants.DRIVE_MAX_POWER_W,
                    min_voltage=Constants.MOTOR_MIN_VOLTAGE_V,
                    max_voltage=Constants.MOTOR_MAX_VOLTAGE_V,
                    max_velocity=Constants.DRIVE_MAX_VELOCITY_REV_S,
                    default_velocity_limit=Constants.DRIVE_DEFAULT_VELOCITY_LIMIT,
                    default_accel_limit=Constants.DRIVE_DEFAULT_ACCEL_LIMIT,
                    max_position_slip=Constants.DRIVE_MAX_POSITION_SLIP,
                    max_velocity_slip=Constants.DRIVE_MAX_VELOCITY_SLIP,
                    throttle_temp=Constants.MOTOR_THROTTLE_TEMP_C,
                    fault_temp=Constants.MOTOR_FAULT_TEMP_C,
                    motor_derate_temp=Constants.MOTOR_DERATE_TEMP_C,
                    motor_fault_temp=Constants.MOTOR_WINDING_FAULT_TEMP_C,
                    continuous_rotation=Constants.MOTOR_CONTINUOUS_ROTATION,
                    save=Constants.SAVE_MOTOR_LIMITS_TO_FLASH,
                )
            if module.steer_enabled:
                print(f"  Configuring {module.config.name} steer motor {module.steer.id}...")
                await module.steer.configure_limits(
                    max_current=Constants.STEER_MAX_CURRENT_A,
                    max_power=Constants.STEER_MAX_POWER_W,
                    min_voltage=Constants.MOTOR_MIN_VOLTAGE_V,
                    max_voltage=Constants.MOTOR_MAX_VOLTAGE_V,
                    max_velocity=Constants.STEER_MAX_VELOCITY_REV_S,
                    default_velocity_limit=Constants.STEER_DEFAULT_VELOCITY_LIMIT,
                    default_accel_limit=Constants.STEER_DEFAULT_ACCEL_LIMIT,
                    throttle_temp=Constants.MOTOR_THROTTLE_TEMP_C,
                    fault_temp=Constants.MOTOR_FAULT_TEMP_C,
                    motor_derate_temp=Constants.MOTOR_DERATE_TEMP_C,
                    motor_fault_temp=Constants.MOTOR_WINDING_FAULT_TEMP_C,
                    continuous_rotation=Constants.MOTOR_CONTINUOUS_ROTATION,
                    save=Constants.SAVE_MOTOR_LIMITS_TO_FLASH,
                )

        print("Starting controller...")
        controller = Controller()
        
        print("Starting kinematics")
        drive_limits = [module.drive.velocity_limit for _, module in active_entries if module.drive_enabled]
        drive_vel_limit = min(drive_limits) if drive_limits else Constants.DRIVE_MAX_VELOCITY_REV_S
        max_drive_speed = (drive_vel_limit / Constants.DRIVE_MOTOR_GEAR_RATIO) * (math.pi * Constants.WHEEL_DIAMETER)
        effective_max_speed = min(Constants.MAX_SPEED, max_drive_speed)
        if Constants.MAX_SPEED > max_drive_speed:
            required_rev_s = (Constants.MAX_SPEED / (math.pi * Constants.WHEEL_DIAMETER)) * Constants.DRIVE_MOTOR_GEAR_RATIO
            print(
                f"Note: Capping max speed from {Constants.MAX_SPEED:.2f} m/s to {effective_max_speed:.3f} m/s "
                f"to match drive velocity limit ({drive_vel_limit:.2f} rev/s). "
                f"For {Constants.MAX_SPEED:.2f} m/s, max_velocity needs to be >= {required_rev_s:.2f} rev/s."
            )
        kinematics = SwerveKinematics(max_speed=effective_max_speed)
        
        print("Starting time monotonic")
        prev_time = time.monotonic()

        print("Setting continuous PID controller")
        
        # -- Steer Processing --
        heading_pid = PIDController(Constants.HEADING_KP, Constants.HEADING_KI, Constants.HEADING_KD)
        heading_pid.enableContinuousInput(-math.pi, math.pi) # allows for smooth wrap around

        velocity_x: float = 0.0
        velocity_y: float = 0.0
        clamped_angular_vel: float = 0.0

        # Query real initial motor positions before entering the loop
        await sw_drive.update()
        last_steer_pos = [module.steer.position for module in sw_drive.modules]
        prev_zero_pressed = False

        # Discard stale initial attitude frames before pi3hat applies mounting_deg
        print("Warming up IMU...")
        for _ in range(10):
            attitude = await transport.attitude()
            if attitude is not None:
                yaw_offset = attitude.euler_rad.yaw
            await asyncio.sleep(0.05)

        last_telem_time = 0.0

        try:
            arduino = ArduinoController("/dev/ttyACM0")
            arduino.set_led_pulse(255, 100, 0)  # long pulsing orange
            print("Arduino connected on /dev/ttyACM0")
        except Exception as e:
            print(f"Arduino unavailable ({e}); continuing without Arduino.")
            arduino = None

        print("Entering control loop (press Y to zero steer offsets, Start to zero heading)...")
        while True:
            # -- Handle IMU First --
            attitude = await transport.attitude()
            heading_radians = 0.0
            if attitude is not None:
                raw_yaw = attitude.euler_rad.yaw # in radians
            
                if yaw_offset is None:
                    yaw_offset = raw_yaw # starting dir = 0
                
                # copied from old swerve code
                # resets offset to current pos
                if controller.get_button(XboxMapping.BUTTON_START):
                    yaw_offset = raw_yaw

                # pi3hat uses NED (+Z down, CW positive); WPILib expects NWU (+Z up, CCW positive)
                delta_yaw = -(raw_yaw - yaw_offset)
                heading_radians = math.atan2(math.sin(delta_yaw), math.cos(delta_yaw))
            else:
                heading_radians = 0.0
            
            # Press Y once after aligning all wheels straight forward to zero steer offsets
            zero_pressed = controller.get_button(XboxMapping.BUTTON_Y)
            if zero_pressed and not prev_zero_pressed:
                print("Zeroed steer offsets:")
                for i, module in enumerate(sw_drive.modules):
                    if module.steer_enabled:
                        module.config.steer_offset_rev = module.steer.position
                        last_steer_pos[i] = module.steer.position
                        print(f"  {module.config.name}: steer_offset_rev={module.config.steer_offset_rev:.6f}")
            prev_zero_pressed = zero_pressed

            # -- D-pad -> Arduino arm / wrist --
            if arduino is not None:
                arm_dir = (
                    1 if controller.get_dpad_direction(XboxMapping.DPAD_UP)
                    else -1 if controller.get_dpad_direction(XboxMapping.DPAD_DOWN)
                    else 0
                )
                wrist_dir = (
                    1 if controller.get_dpad_direction(XboxMapping.DPAD_RIGHT)
                    else -1 if controller.get_dpad_direction(XboxMapping.DPAD_LEFT)
                    else 0
                )
                arduino.set_arm(arm_dir)
                arduino.set_wrist(wrist_dir)
                arduino.poll()

            # -- Time delta since last command execution --
            elapsed_time = time.monotonic()
            deltatime = min(elapsed_time - prev_time, Constants.MAX_DT_S)
            prev_time = elapsed_time

            # -- Base controller mapping --
            left_x = controller.get_axis(XboxMapping.LEFT_X)
            left_y = -controller.get_axis(XboxMapping.LEFT_Y)
            
            target_vx = (left_y if abs(left_y) > Constants.TRANSLATION_DEADBAND else 0.0) * effective_max_speed
            target_vy = (-left_x if abs(left_x) > Constants.TRANSLATION_DEADBAND else 0.0) * effective_max_speed
            
            radius, radian = Conversions.getPolarFromControllerCartesian(
                controller.get_axis(XboxMapping.RIGHT_X),
                controller.get_axis(XboxMapping.RIGHT_Y),
                deadband=Constants.ROTATION_DEADBAND,
            )
            
            if radius > 0.0:
                angular_velocity = heading_pid.calculate(heading_radians, radian) # need to calculate set point from imu
                
                target_omega = max(-Constants.MAX_ANGULAR_SPEED, min(angular_velocity, Constants.MAX_ANGULAR_SPEED))
            else:
                heading_pid.reset()
                target_omega = 0.0

            if target_vx == 0.0 and target_vy == 0.0 and target_omega == 0.0:
                velocity_x = 0.0
                velocity_y = 0.0
                clamped_angular_vel = 0.0
            else:
                velocity_x = _slew_limit(velocity_x, target_vx, Constants.MAX_LINEAR_ACCEL, deltatime)
                velocity_y = _slew_limit(velocity_y, target_vy, Constants.MAX_LINEAR_ACCEL, deltatime)
                clamped_angular_vel = _slew_limit(clamped_angular_vel, target_omega, Constants.MAX_ANGULAR_ACCEL, deltatime)
            
            # Fill only active steer angles in their [FL, FR, BR, BL] kinematics slots
            module_angles = [0.0] * len(all_modules)
            for idx, module in active_entries:
                if module.steer_enabled:
                    module_angles[idx] = Conversions.revolutionsToRadians(module)

            if velocity_x == 0.0 and velocity_y == 0.0 and clamped_angular_vel == 0.0:
                # Not holding at a fixed position
                for motor in sw_drive.motors_list.values():
                    motor.stop()
                telem_states = None
                    
                # Holding at a fixed position
                # for i in range(len(sw_drive.modules)):
                #     sw_drive.modules[i].set_state(steer_pos=last_steer_pos[i], drive_vel=0.0)
            else:
                states = kinematics.swerveModuleStates(
                    velocity_x=velocity_x,
                    velocity_y=velocity_y,
                    angular_velocity=clamped_angular_vel,
                    current_angle_radians=module_angles,
                    heading_radians=heading_radians,
                    deltatime=deltatime
                )
                telem_states = states
                
                # loops through each active module using its matching kinematics index
                for i, (idx, module) in enumerate(active_entries):
                    state = states[idx]
                    
                    # Convert desired vals back into units moteus can understand (revolutions, rev/s)
                    steer_pos = Conversions.radianstoRevolutions(state, module) if module.steer_enabled else 0.0
                    drive_vel = Conversions.velocityToRevolutions(state) if module.drive_enabled else 0.0
                    if module.steer_enabled:
                        last_steer_pos[i] = steer_pos
                    
                    # State setting for the module, waiting for it to update
                    module.set_state(
                        steer_pos=steer_pos,
                        drive_vel=drive_vel
                    )

            if Constants.DEBUG_TELEMETRY and (elapsed_time - last_telem_time) >= Constants.DEBUG_TELEMETRY_INTERVAL_S:
                last_telem_time = elapsed_time
                rx = controller.get_axis(XboxMapping.RIGHT_X)
                ry = controller.get_axis(XboxMapping.RIGHT_Y)
                print(
                    f"[TELEM] hdg={math.degrees(heading_radians):+6.1f}deg | "
                    f"cmd vx={velocity_x:+.2f} vy={velocity_y:+.2f} w={clamped_angular_vel:+.2f} | "
                    f"L=({left_x:+.2f},{left_y:+.2f}) R=({rx:+.2f},{ry:+.2f})"
                )
                for idx, module in active_entries:
                    d_tag = f"d{module.drive.id}" if module.drive_enabled else f"d{module.drive.id}!"
                    s_tag = f"s{module.steer.id}" if module.steer_enabled else f"s{module.steer.id}!"
                    act_deg = f"{math.degrees(module_angles[idx]):+6.1f}" if module.steer_enabled else "   ---"
                    if telem_states is not None:
                        st = telem_states[idx]
                        tgt_deg = f"{math.degrees(st.angle.radians()):+6.1f}"
                        raw_dv = Conversions.velocityToRevolutions(st)
                        sent_dv = -raw_dv if module.config.drive_inverted else raw_dv
                        dv_str = f"{sent_dv:+6.2f}" if module.drive_enabled else "   ---"
                    else:
                        tgt_deg = "  STOP"
                        dv_str = "  STOP"
                    di = "T" if module.config.drive_inverted else "F"
                    si = "T" if module.config.steer_inverted else "F"
                    print(
                        f"  {module.config.name} ({d_tag}/{s_tag}): "
                        f"tgt={tgt_deg} act={act_deg} dvel={dv_str} rev/s (di={di} si={si})"
                    )
                    
            await sw_drive.update()

            await asyncio.sleep(Constants.LOOP_DT_S)  # ~50 Hz, well inside watchdog_timeout
    except Exception as e:
        print(f"Error: {e}")
    finally:
        if arduino is not None:
            arduino.close()
        if sw_drive is not None:
            for motor in sw_drive.motors_list.values():
                motor.stop()
            await sw_drive.update()
        
    
if __name__ == '__main__':
    asyncio.run(main())