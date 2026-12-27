import asyncio
import moteus
import moteus_pi3hat.pi3hat_device as pi3hat

busses = [1, 2, 3, 4, 5]
id_range = range(1, 20) # checks the first 20 ids
time_per_motor = 0.05 # in seconds

async def find_ids(parent=None):
    if parent is None:
        parent = pi3hat.Pi3HatDevice()
    architecture = {}
    
    for bus in busses:
        # copy and pasted code i have no idea what this does but it works
        child = pi3hat.Pi3HatChildDevice(parent, bus)
        routing_table = {moteus.DeviceAddress(can_id=i): child for i in id_range}
        transport = moteus.TransportWrapper([child], routing_table=routing_table)

        found = []
        for id in id_range:
            cmd = moteus.Controller(id=id, transport=transport).make_query()
            try:
                response = await asyncio.wait_for(transport.cycle([cmd]), timeout=time_per_motor)
                if response:
                    found.append(id)
            except asyncio.TimeoutError:
                pass

        print(f"JC{bus}: {found}")
        architecture[bus] = found
    
    return architecture
    
if __name__ == "__main__":
    asyncio.run(find_ids())