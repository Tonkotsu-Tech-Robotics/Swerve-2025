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

async def main():
    sw_drive: SwerveDrive | None = None
    yaw_offset = None
    
    try:
        transport = moteus_pi3hat.Pi3HatRouter(
            mounting_deg={
                'roll': 0,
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

        front_left = SwerveModule(
            drive=SwerveMotor(12, transport),
            steer=SwerveMotor(11, transport),
            config=ModuleConfig(
                name="FL",
                steer_offset_rev=0.312729,
                steer_inverted=False,
            )
        )

        front_right = SwerveModule(
            drive=SwerveMotor(13, transport),
            steer=SwerveMotor(14, transport),
            config=ModuleConfig(
                name="FR",
                steer_offset_rev=0.134552,
                steer_inverted=True
            )
        )

        back_right = SwerveModule(
            drive=SwerveMotor(15, transport),
            steer=SwerveMotor(16, transport),
            config=ModuleConfig(
                name="BR",
                steer_offset_rev=0.378342,
                steer_inverted=True,
                drive_inverted=False
            )
        )

        back_left = SwerveModule(
            drive=SwerveMotor(17, transport),
            steer=SwerveMotor(18, transport),
            config=ModuleConfig(
                name="BL",
                steer_offset_rev=0.348053,
                steer_inverted=True
            )
        )

        all_modules = [front_left, front_right, back_right, back_left]
        active_entries = await detect_active_modules(all_modules, transport)
        if not active_entries:
            print("No complete swerve modules detected. Exiting.")
            return

        sw_drive = SwerveDrive(
            [module for _, module in active_entries],
            transport
        )
        
        print("Configuring current and power limits...")
        for motor in sw_drive.motors_list.values():
            print(f"  Configuring motor {motor.id}...")
            await motor.configure_limits(
                max_current=2, # 1 amp(s)
                max_power=300, # 300 watts max
                max_velocity=3, # 3 rev / sec
                throttle_temp=50, # 50 degrees Celcius
                fault_temp=60, # 60 degrees Celcius
                save=False
            )

        print("Starting controller...")
        controller = Controller()
        
        print("Starting kinematics")
        drive_vel_limit = min(module.drive.velocity_limit for _, module in active_entries)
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
        heading_pid = PIDController(4.0, 0.0, 0.1) # magic values, replace them with actually tested vals
        heading_pid.enableContinuousInput(-math.pi, math.pi) # allows for smooth wrap around

        clamped_angular_vel: float = 0.0

        # Query real initial motor positions before entering the loop
        await sw_drive.update()
        last_steer_pos = [module.steer.position for module in sw_drive.modules]
        prev_zero_pressed = False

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
                for i, module in enumerate(sw_drive.modules):
                    module.config.steer_offset_rev = module.steer.position
                    last_steer_pos[i] = module.steer.position
                print("Zeroed steer offsets:")
                for module in sw_drive.modules:
                    print(f"  {module.config.name}: steer_offset_rev={module.config.steer_offset_rev:.6f}")
            prev_zero_pressed = zero_pressed

            # -- Base controller mapping --
            left_x = controller.get_axis(XboxMapping.LEFT_X)
            left_y = -controller.get_axis(XboxMapping.LEFT_Y)
            
            velocity_x = (left_y if abs(left_y) > Constants.CONTROLLER_DEADBAND else 0.0) * effective_max_speed
            velocity_y = (-left_x if abs(left_x) > Constants.CONTROLLER_DEADBAND else 0.0) * effective_max_speed
            
            radius, radian = Conversions.getPolarFromControllerCartesian(
                controller.get_axis(XboxMapping.RIGHT_X),
                controller.get_axis(XboxMapping.RIGHT_Y)
            )
            
            if radius > 0.0:
                angular_velocity = heading_pid.calculate(heading_radians, radian) # need to calculate set point from imu
                
                clamped_angular_vel = max(-Constants.MAX_ANGULAR_SPEED, min(angular_velocity, Constants.MAX_ANGULAR_SPEED))
            else:
                heading_pid.reset()
                clamped_angular_vel = 0.0
            
            # Fill only active modules in their [FL, FR, BR, BL] kinematics slots
            module_angles = [0.0] * len(all_modules)
            for idx, module in active_entries:
                module_angles[idx] = Conversions.revolutionsToRadians(module)
            
            # -- Time delta since last command execution
            elapsed_time = time.monotonic()
            deltatime = elapsed_time - prev_time
            prev_time = elapsed_time

            if velocity_x == 0.0 and velocity_y == 0.0 and clamped_angular_vel == 0.0:
                # Not holding at a fixed position
                for motor in sw_drive.motors_list.values():
                    motor.stop()
                    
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
                
                # loops through each active module using its matching kinematics index
                for i, (idx, module) in enumerate(active_entries):
                    state = states[idx]
                    
                    # Convert desired vals back into units moteus can understand (revolutions, rev/s)
                    steer_pos = Conversions.radianstoRevolutions(state, module)
                    drive_vel = Conversions.velocityToRevolutions(state)
                    last_steer_pos[i] = steer_pos
                    
                    # State setting for the module, waiting for it to update
                    module.set_state(
                        steer_pos=steer_pos,
                        drive_vel=drive_vel
                    )
                    
            await sw_drive.update()

            await asyncio.sleep(0.02)  # ~50 Hz, well inside watchdog_timeout
    except Exception as e:
        print(f"Error: {e}")
    finally:
        if sw_drive is not None:
            for motor in sw_drive.motors_list.values():
                motor.stop()
            await sw_drive.update()
        
    
if __name__ == '__main__':
    asyncio.run(main())