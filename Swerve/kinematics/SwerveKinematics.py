# Pure software calculations, there should be no hardware related calls in here
class SwerveKinematics:
    def __init__(self, module_positions: list[tuple[float, float]]):
        self.module_positions = module_positions