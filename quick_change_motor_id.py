import asyncio
import moteus
import moteus_pi3hat.pi3hat_device as pi3hat
from find_motor_ids import find_ids

async def main():
    print("Ensure that your chosen motor will not conflict with other IDs!")

    parent = pi3hat.Pi3HatDevice()

    print("Found IDs")
    architecture = await find_ids(parent=parent)

    # add a bit of error safety 
    current = int(input("Input the current motor ID: ").strip())
    desired = int(input("Input your desired motor ID: ").strip())

    print("")
    print("Only input this if you have conflicting IDs on different busses. Otherwise, press Enter.")
    bus_input = input("(OPTIONAL) Input the bus this is on: ").strip()

    if bus_input:
        target_bus = int(bus_input)
        # use bus that the user specified, error check first to make sure it's there
        if target_bus not in architecture or current not in architecture[target_bus]:
            print(f"Motor ID {current} was not found on JC{target_bus}.")
            return
    else:
        # find bus items
        matches = [
            bus for bus, 
            ids in architecture.items() 
            if current in ids
        ]
        
        if len(matches) == 0:
            print(f"Motor ID {current} was not found on any bus.")
            return
        
        if len(matches) > 1:
            print(f"Motor ID {current} was found on multiple buses: {matches}. Re-run and specify the bus.")
            return
        
        # should only match one (hopefully)
        target_bus = matches[0]

    # make sure the motor doesn't already exist (no duplicates)
    if desired in architecture.get(target_bus, []) and desired != current:
        print(f"Warning: ID {desired} already exists on JC{target_bus}. Aborting to avoid conflict.")
        return

    print(f"Changing motor ID {current} -> {desired} on JC{target_bus}...")

    child = pi3hat.Pi3HatChildDevice(parent, target_bus)

    routing_table = {
        moteus.DeviceAddress(can_id=current): child,
        moteus.DeviceAddress(can_id=desired): child,
    }
    
    transport = moteus.TransportWrapper([child], routing_table=routing_table)

    controller_old = moteus.Controller(id=current, transport=transport)
    controller_new = moteus.Controller(id=desired, transport=transport)

    # actual commands to run to change ids
    s_old = moteus.Stream(controller_old, verbose=True)
    await s_old.flush_read()
    await s_old.write_message(b"tel stop")
    await s_old.flush_read()
    await s_old.write_message(f"conf set id.id {desired}".encode("utf8"))

    await asyncio.sleep(0.2)

    s_new = moteus.Stream(controller_new, verbose=True)
    await s_new.flush_read()
    await s_new.write_message(b"tel stop")
    await s_new.flush_read()
    await s_new.command(b"conf write")

    print(f"Done! Motor ID {current} changed to {desired} on JC{target_bus} and saved.")

if __name__ == "__main__":
    asyncio.run(main())