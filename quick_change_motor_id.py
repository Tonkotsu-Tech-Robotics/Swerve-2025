import asyncio
import moteus
import moteus_pi3hat
from find_motor_ids import find_ids

async def main():
    print("Ensure that your chosen motor will not conflict with other IDs!")
    
    print("Found IDs")
    architecture = await find_ids()
    current = input("Input the current motor ID: ")
    desired = input("Input your desired motor ID: ")
    print("")
    print("Only input this if you have conflicting IDs on different busses. Otherwise, press Enter.")
    bus = input("(OPTIONAL) Input the bus this is on: ")
    
asyncio.run(main())