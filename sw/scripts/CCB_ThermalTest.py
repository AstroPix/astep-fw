# Select 5 pixels per chip that are not noisy
# Create array of row/col indices
# Iterate through main.py using config_none for each
import subprocess
import numpy as np
import os

yaml_files=['w102q12_CCB_Thermal_Test_May21_chip0', 'w102q12_CCB_Thermal_Test_May21_chip1',
            'w102q12_CCB_Thermal_Test_May21_chip2', 'w102q12_CCB_Thermal_Test_May21_chip3',
            'w102q12_CCB_Thermal_Test_May21_chip0_col30', 'w102q12_CCB_Thermal_Test_May21_chip1_col30',
            'w102q12_CCB_Thermal_Test_May21_chip2_col30', 'w102q12_CCB_Thermal_Test_May21_chip3_col30']

for yaml_file in yaml_files:
    # subprocess.run(["python","main.py",
    #                  "-y", yaml_file,
    #                 '-c', '4',
    #                 '-T', '0.17',
    #                 '-x', 'cmod',
    #                 '-i', '0 0 0 0'])
    os.system(f"python main.py -y {yaml_file} -c 4 -T 0.17 -x cmod -i 0 0 0 0")