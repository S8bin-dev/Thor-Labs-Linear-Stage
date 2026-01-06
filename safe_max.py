from pylablib.devices import Thorlabs
import time

# === KVS30/M Stage Constants ===
# Measured hardware limits (from limit switch testing)
STEPS_PER_MM = 34304
HW_MIN_POSITION = -2078      # Hardware reverse limit (steps)
HW_MAX_POSITION = 615707     # Hardware forward limit (steps)

# Safe operating range (with margin from hardware limits)
SAFE_MIN_POSITION = 0        # Home position (steps)
SAFE_MAX_POSITION = 615000   # Safe max, ~700 steps from hw limit
SAFE_TRAVEL_MM = SAFE_MAX_POSITION / STEPS_PER_MM  # ~17.9mm

def main():
    print("--- Thorlabs Stage Controller ---")

    # Connect via serial port on Linux
    # The device appears as /dev/ttyUSB0 when connected
    serial_port = "/dev/ttyUSB0"
    
    print(f"Attempting to connect to {serial_port}...")

    try:
        # Use the serial port directly with KinesisMotor
        with Thorlabs.KinesisMotor(serial_port, is_rack_system=False) as stage:
            print("Connected successfully!")
            
            # 1. INFO - Print device info
            info = stage.get_device_info()
            print(f"Device Info: {info}")
            
            # 2. CHECK STATUS
            print("\n--- Status Check ---")
            status = stage.get_status()
            print(f"Status: {status}")
            
            is_homed = stage.is_homed()
            print(f"Is Homed: {is_homed}")
            
            current_pos = stage.get_position()
            print(f"Current Position: {current_pos}")
            
            # 2.5 ENABLE the stage (required before motion commands)
            print("\n--- Enabling Stage ---")
            if 'enabled' not in status:
                stage._enable_channel()  # Use internal method
                time.sleep(0.5)
                status = stage.get_status()
                print(f"Status after enable: {status}")
            
            # 3. HOME (only if not already homed)
            if not is_homed:
                print("\nStage is NOT homed. Attempting to home...")
                print("(This may take a minute - watch for physical movement)")
                stage.home(sync=False)  # Start homing but don't wait
                time.sleep(2)  # Give it a moment
                
                # Check if it started moving
                new_status = stage.get_status()
                print(f"Status after home command: {new_status}")
                
                # Now wait for home to complete
                stage.wait_for_home(timeout=120)
                print("Homing complete.")
            else:
                print("\nStage is already homed - skipping homing step.")

            # 4. SHOW LIMITS & MOVE TO SAFE MAXIMUM
            print("\n--- Stage Limits ---")
            print(f"Safe Range: {SAFE_MIN_POSITION} to {SAFE_MAX_POSITION} steps")
            print(f"Safe Range: 0 to {SAFE_TRAVEL_MM:.1f} mm")
            print(f"Hardware Limits: {HW_MIN_POSITION} to {HW_MAX_POSITION} steps")
            
            print("\n--- Moving to Safe Maximum ---")
            current_pos = stage.get_position()
            print(f"Current Position: {current_pos} steps ({current_pos/STEPS_PER_MM:.2f}mm)")

            print(f"Moving to safe maximum: {SAFE_MAX_POSITION} steps (~{SAFE_TRAVEL_MM:.1f}mm)...")
            
            stage.move_to(SAFE_MAX_POSITION) 
            stage.wait_move()
            
            new_pos = stage.get_position()
            print(f"Final Position: {new_pos} steps ({new_pos/STEPS_PER_MM:.2f}mm)")
            print("Done - stage is at safe maximum position!")

    except Exception as e:
        print(f"\nERROR: {e}")
        print("-" * 30)
        print("TROUBLESHOOTING:")
        print("1. If 'Permission denied': Run 'sudo chmod 666 /dev/ttyUSB0' just to test.")
        print("2. If 'Busy': Unplug and replug the USB cable.")

if __name__ == "__main__":
    main()