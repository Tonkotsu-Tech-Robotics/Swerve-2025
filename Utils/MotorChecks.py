import asyncio
import moteus_pi3hat
from Swerve.SwerveModule import SwerveModule


async def detect_active_modules(
    all_modules: list[SwerveModule],
    transport: moteus_pi3hat.Pi3HatRouter,
    timeout_seconds: float = 0.05,
) -> list[tuple[int, SwerveModule]]:
    """
    Probes each motor individually with a short timeout.
    Returns (kinematics_index, module) pairs for modules where both drive and steer respond.
    """
    active: list[tuple[int, SwerveModule]] = []
    print("Checking connected motors...")
    for i, module in enumerate(all_modules):
        missing_ids = []
        for role, motor in (("drive", module.drive), ("steer", module.steer)):
            try:
                response = await asyncio.wait_for(
                    transport.cycle([motor.controller.make_query()]),
                    timeout=timeout_seconds,
                )
                if not response:
                    missing_ids.append(f"{role} {motor.id}")
            except asyncio.TimeoutError:
                missing_ids.append(f"{role} {motor.id}")

        if missing_ids:
            print(f"  Skipping {module.config.name} (no response from: {', '.join(missing_ids)})")
        else:
            print(f"  OK: {module.config.name} (drive {module.drive.id}, steer {module.steer.id})")
            active.append((i, module))

    return active
