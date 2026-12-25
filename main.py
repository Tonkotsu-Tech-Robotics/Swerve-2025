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
import Utils.Conversions as Conversions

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
            drive=SwerveMotor(11, transport),
            steer=SwerveMotor(12, transport),
            config=ModuleConfig("FL", (1, -1), 0) # TODO: Get abs enc offset from 0 pos
        )

        front_right = SwerveModule(
            drive=SwerveMotor(13, transport),
            steer=SwerveMotor(14, transport),
            config=ModuleConfig("FR", (1, 1), 0) # TODO: Get abs enc offset from 0 pos
        )

        back_right = SwerveModule(
            drive=SwerveMotor(15, transport),
            steer=SwerveMotor(16, transport),
            config=ModuleConfig("BR", (-1, 1), 0) # TODO: Get abs enc offset from 0 pos
        )

        back_left = SwerveModule(
            drive=SwerveMotor(17, transport),
            steer=SwerveMotor(18, transport),
            config=ModuleConfig("BL", (-1, -1), 0) # TODO: Get abs enc offset from 0 pos
        )

        sw_drive = SwerveDrive(
            [front_right, back_right, back_left],
            transport
        )
        
        print("Configuring limits...")
        for motor in sw_drive.motors_list.values():
            print(f"  Configuring motor {motor.id}...")
            await motor.configure_limits(8, 300, False)

        print("Starting controller...")
        controller = Controller()
        
        print("Starting kinematics")
        kinematics = SwerveKinematics()
        
        print("Starting time monotonic")
        prev_time = time.monotonic()

        print("Entering control loop...")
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

                heading_radians = raw_yaw - yaw_offset
            else:
                heading_radians = 0.0
            
            # -- Base controller mapping --
            left_x = controller.get_axis(XboxMapping.LEFT_X)
            left_y = -controller.get_axis(XboxMapping.LEFT_Y)
            
            radius, radian = Conversions.getPolarFromControllerCartesian(
                controller.get_axis(XboxMapping.RIGHT_X),
                controller.get_axis(XboxMapping.RIGHT_Y)
            )
            
            # -- Drive Processing --
            drive_vel = left_y * 8.0 if abs(left_y) > 0.1 else 0.0
            steer_pos = left_x * 1.0 if abs(left_x) > 0.1 else 0.0
            
            # -- Steer Processing --
            heading_pid = PIDController(4.0, 0.0, 0.1) # magic values, replace them with actually tested vals
            heading_pid.enableContinuousInput(-math.pi, math.pi)
            
            angular_velocity = heading_pid.calculate(heading_radians, radian) # need to calculate set point from imu
            
            # TODO: Apply conversion to fetched vals
            module_angles = [Conversions.revolutionsToRadians(module) for module in sw_drive.modules]
            
            # -- Time delta since last command execution
            elapsed_time = time.monotonic()
            
            deltatime = elapsed_time - prev_time
            prev_time = elapsed_time
            
            states = kinematics.swerveModuleStates(
                velocity_x=left_x,
                velocity_y=left_y,
                angular_velocity=angular_velocity,
                current_angle_radians=module_angles,
                heading_radians=heading_radians,
                deltatime=deltatime
            )
            
            for i in range(len(sw_drive.modules)):
                module = sw_drive.modules[i]
                state = states[i]
                
                # Convert desired vals back into units moteus can understand (revolutions, rev/s)
                steer_pos = Conversions.radianstoRevolutions(state, module)
                drive_vel = Conversions.velocityToRevolutions(state)
                
                # State setting for the module, waiting for it to update
                module.set_state(
                    steer_pos=steer_pos,
                    drive_vel=drive_vel
                )
                
                await sw_drive.update()
            
            print(f"lx={left_x:.2f} ly={left_y:.2f} drive_vel={drive_vel:.2f} steer_pos={steer_pos:.2f}")
            for module in sw_drive.modules:
                module.set_state(steer_pos=steer_pos, drive_vel=drive_vel)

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