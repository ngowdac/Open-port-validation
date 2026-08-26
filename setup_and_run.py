import os
import glob
import subprocess
import sys
 
def install_wheels(wheels_dir):
    """Installs all .whl files found in the specified directory."""
    # Find all wheel files in the wheels/windows directory
    wheel_files = glob.glob(os.path.join(wheels_dir, "*.whl"))
   
    if not wheel_files:
        print(f"No .whl files found in '{wheels_dir}'. Skipping installation.")
        return
 
    print(f"Found {len(wheel_files)} packages to install.")
   
    # Install each wheel from the local directory
    for wheel in wheel_files:
        print(f"Installing: {os.path.basename(wheel)}")
        try:
            subprocess.check_call([
                sys.executable,
                "-m", "pip",
                "install",
                "--no-index",
                f"--find-links={wheels_dir}",
                wheel
            ])
        except subprocess.CalledProcessError as e:
            print(f"Error installing {wheel}: {e}")
            sys.exit(1)
 
def run_main_script(script_path):
    """Launches the main application script."""
    if not os.path.exists(script_path):
        print(f"Error: Main script '{script_path}' not found.")
        sys.exit(1)
       
    print(f"Starting application: {script_path}")
    try:
        subprocess.check_call([sys.executable, script_path])
    except subprocess.CalledProcessError as e:
        print(f"Application exited with error: {e}")
        sys.exit(e.returncode)
 
if __name__ == "__main__":
    # --- CONFIGURATION ---
    # Path updated to point to the windows subdirectory
    WHEELS_DIRECTORY = os.path.join(".", "wheels", "windows")  
    MAIN_SCRIPT = "open_port_main.py"
    # ---------------------
 
    print("Starting environment setup...")
    install_wheels(WHEELS_DIRECTORY)
    print("Setup completed successfully.\n" + "="*40)
   
    run_main_script(MAIN_SCRIPT)