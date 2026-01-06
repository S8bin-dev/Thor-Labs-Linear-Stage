#!/usr/bin/env python3
"""
Home the KVS30/M Thorlabs Vertical Stage.
This script moves the stage to its home (zero) position.
"""

from pylablib.devices import Thorlabs
import time

# Connection settings
SERIAL_PORT = "/dev/ttyUSB0"

def main():
    print("--- Thorlabs Stage Homing ---")
    print(f"Connecting to {SERIAL_PORT}...")

    try:
        with Thorlabs.KinesisMotor(SERIAL_PORT, is_rack_system=False) as stage:
            print("Connected successfully!")
            
            # Enable the stage (required for motion)
            stage._enable_channel()
            time.sleep(0.3)
            
            # Check current status
            status = stage.get_status()
            current_pos = stage.get_position()
            print(f"Current Position: {current_pos}")
            print(f"Status: {status}")
            
            # Check if already homed
            if stage.is_homed():
                print("\nStage is already homed.")
                
                # Move to position 0 (home position)
                if abs(current_pos) > 10:
                    print("Moving to home position (0)...")
                    stage.move_to(0)
                    stage.wait_move()
                    print(f"Final Position: {stage.get_position()}")
                else:
                    print("Already at home position.")
            else:
                # Perform homing sequence
                print("\nStage is NOT homed. Starting homing sequence...")
                print("(Watch for physical movement)")
                
                stage.home(sync=False)
                time.sleep(1)
                
                # Show status while homing
                status = stage.get_status()
                print(f"Homing status: {status}")
                
                # Wait for homing to complete
                stage.wait_for_home(timeout=120)
                print("Homing complete!")
                print(f"Final Position: {stage.get_position()}")
            
            print("\nDone - stage is at home position!")

    except Exception as e:
        print(f"\nERROR: {e}")
        print("-" * 30)
        print("TROUBLESHOOTING:")
        print("1. Check USB connection")
        print("2. Run: sudo chmod 666 /dev/ttyUSB0")

if __name__ == "__main__":
    main()
