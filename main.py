import asyncio
import moteus_pi3hat
from Swerve.SwerveDrive import SwerveDrive
from Swerve.SwerveModule import SwerveModule
from Swerve.SwerveMotor import SwerveMotor
from Swerve.kinematics.SwerveKinematics import SwerveKinematics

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

        br = SwerveModule(
            drive=SwerveMotor(15, transport),
            steer=SwerveMotor(16, transport)
        )

        sw_drive = SwerveDrive(
            [br], 
            transport
        )

        knmtc = SwerveKinematics(
            enc_pos={
                # (x, y), relative to the rasp pi imu rotation
                "fr": (1, 1),
                "fl": (1, -1),
                "br": (1, -1),
                "bl": (-1, -1)
            }
        )

        while True:
            

    except:
        print("Error")
        
    
if __name__ == '__main__':
    asyncio.run(main())