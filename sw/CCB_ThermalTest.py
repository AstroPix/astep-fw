# Select 5 pixels per chip that are not noisy
# Create array of row/col indices
# Iterate through main.py using config_none for each
import subprocess
import numpy as np
import os

# yaml_files=['w102q12_CCB_Thermal_Test_May21_chip0', 'w102q12_CCB_Thermal_Test_May21_chip1',
#             'w102q12_CCB_Thermal_Test_May21_chip2', 'w102q12_CCB_Thermal_Test_May21_chip3',
#             'w102q12_CCB_Thermal_Test_May21_chip0_c30', 'w102q12_CCB_Thermal_Test_May21_chip1_c30',
#             'w102q12_CCB_Thermal_Test_May21_chip2_c30', 'w102q12_CCB_Thermal_Test_May21_chip3_c30',
#             'w102q12_CCB_Thermal_Test_May21_chip0']

# for yaml_file in yaml_files:
#     # subprocess.run(["./run_main.ps1",
#     #                  "-y", yaml_file,
#     #                 '-c', '4',
#     #                 '-T', '0.17',
#     #                 '-x', 'cmod',
#     #                 '-i', '0 0 0 0'])
#     result = subprocess.run(
#         ["powershell.exe", "-ExecutionPolicy", "Bypass", "-File", "run_main.ps1",
#         "-y", yaml_file,
#                     '-c', '4',
#                     '-T', '0.33',
#                     '-x', 'cmod',
#                     '-i', '0', '0', '0', '0']
#         # capture_output=True,
#         # text=True
#     )
#     #os.system(f"run_main.ps1 -y {yaml_file} -c 4 -T 0.17 -x cmod -i 0 0 0 0")

for chip in range(4):
    for r, c in [(0, 10), (17, 17), (32, 32)]:
        print(chip, r, c)
        subprocess.run(["powershell.exe", "-ExecutionPolicy", "Bypass", "-File", "run_main.ps1", '-x', 'astep', '-y', 'quadchip_allOff_Optimized', "-c", "4", '-T', "0.5", "-i", "0", f"{chip}", f"{r}", f"{c}"])
