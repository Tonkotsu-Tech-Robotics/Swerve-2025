class ModuleConfig:
    def __init__(
        self,
        name: str,
        location_xy: tuple[float, float],
        steer_offset_rev: float = 0.0,
        drive_inverted: bool = False,
        steer_inverted: bool = False,
    ):
        self.name = name
        self.location_xy = location_xy
        # this is the abs enc offset from 0, which needs to be set per module and is a fixed value depending on the hardware config
        self.steer_offset_rev = steer_offset_rev
        self.drive_inverted = drive_inverted
        self.steer_inverted = steer_inverted