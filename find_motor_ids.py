import asyncio
import moteus
import moteus_pi3hat.pi3hat_device as pi3hat

busses = [1, 2, 3, 4, 5]
id_range = range(1, 20) # checks the first 20 ids

async def main():
    parent = pi3hat.Pi3HatDevice()
    
    