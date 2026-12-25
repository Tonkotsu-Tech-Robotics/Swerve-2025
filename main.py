import asyncio
import moteus_pi3hat
from Swerve.SwerveDrive import SwerveDrive
from Swerve.SwerveModule import SwerveModule
from Swerve.SwerveMotor import SwerveMotor
from Utils.kinematics.ModuleConfig import ModuleConfig
from Utils.kinematics.SwerveKinematics import SwerveKinematics
from Utils.Controller import Controller, XboxMapping

async def main():
    try:
        transport = moteus_pi3hat.Pi3HatRouter(
            mounting_def={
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

        fl = SwerveModule(
            drive=SwerveMotor(11, transport),
            steer=SwerveMotor(12, transport),
            config=ModuleConfig("FL", (1, -1), 0) # TODO: Get abs enc offset from 0 pos
        )

        fr = SwerveModule(
            drive=SwerveMotor(13, transport),
            steer=SwerveMotor(14, transport),
            config=ModuleConfig("FR", (1, 1), 0) # TODO: Get abs enc offset from 0 pos
        )

        br = SwerveModule(
            drive=SwerveMotor(15, transport),
            steer=SwerveMotor(16, transport),
            config=ModuleConfig("BR", (-1, 1), 0) # TODO: Get abs enc offset from 0 pos
        )

        bl = SwerveModule(
            drive=SwerveMotor(17, transport),
            steer=SwerveMotor(18, transport),
            config=ModuleConfig("BL", (-1, -1), 0) # TODO: Get abs enc offset from 0 pos
        )

        sw_drive = SwerveDrive(
            [br], 
            transport
        )

        kinematics = SwerveKinematics()
        controller = Controller()

        while True:
            # left joystick for movement
            left_x = controller.get_axis(XboxMapping.LEFT_X)
            left_y = controller.get_axis(XboxMapping.LEFT_Y)

    except:
        print("Error")
        
    
if __name__ == '__main__':
    asyncio.run(main())