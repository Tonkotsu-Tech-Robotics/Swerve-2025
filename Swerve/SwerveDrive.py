import moteus
from Swerve.SwerveModule import SwerveModule

class SwerveDrive:
    def __init__(self, modules: list[SwerveModule], transport):
        self.transport = transport
        self.modules = modules

        # Makes a lookup table for finding individual enabled motors instantly
        self.motors_list = {
            motor.id: motor
            for module in self.modules
            for motor in module.active_motors
        }

    async def update(self):
        """
        Updates all motors in a cycle
        """
        commands = []
        for module in self.modules:
            commands.extend(module.command_list())

        results = await self.transport.cycle(commands)

        # Loops thru each motor
        for result in results:
            motor = self.motors_list.get(result.id)
            # Makes sure the motor exists and then applies the command to that motor.
            if motor is not None:
                motor.apply_result(result)