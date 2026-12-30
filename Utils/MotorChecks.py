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
    Enables whichever motors respond and returns (kinematics_index, module) pairs
    for modules with at least one responding motor.
    """
    active: list[tuple[int, SwerveModule]] = []
    print("Checking connected motors...")
    for i, module in enumerate(all_modules):
        status = {}
        for role, motor in (("drive", module.drive), ("steer", module.steer)):
            ok = False
            try:
                response = await asyncio.wait_for(
                    transport.cycle([motor.controller.make_query()]),
                    timeout=timeout_seconds,
                )
                ok = bool(response)
            except asyncio.TimeoutError:
                ok = False
            status[role] = ok

        module.drive_enabled = status["drive"]
        module.steer_enabled = status["steer"]

        if module.drive_enabled and module.steer_enabled:
            print(f"  OK: {module.config.name} (drive {module.drive.id}, steer {module.steer.id})")
            active.append((i, module))
        elif module.drive_enabled or module.steer_enabled:
            drive_label = f"drive {module.drive.id} OK" if module.drive_enabled else f"drive {module.drive.id} missing"
            steer_label = f"steer {module.steer.id} OK" if module.steer_enabled else f"steer {module.steer.id} missing"
            print(f"  PARTIAL: {module.config.name} ({drive_label}, {steer_label})")
            active.append((i, module))
        else:
            print(f"  Skipping {module.config.name} (no response from: drive {module.drive.id}, steer {module.steer.id})")

    return active
