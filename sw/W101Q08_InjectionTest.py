# Select 5 pixels per chip that are not noisy
# Create array of row/col indices
# Iterate through main.py using config_none for each
import subprocess
import numpy as np
import os
import sys


chip = 0
c=3
for r in [0,5,15,30,34]:
    print(f"Chip {chip}, Row {r}, Col {c}")
    for inj in [100, 300, 500, 700]:
        print(f"Beginning {inj}mV Injection")
        subprocess.run(["python",".\main.py", "-x", "astep", "-y", "quadchip_allOff_Optimized_2","-c","4","-T","0.5","--vinj",f"{inj}","-i","0",f"{chip}",f"{r}",f"{c}","-o",f"data/2026.10.21_AdditionalTesting/30sInj{inj}_Direct_Col3_Row{r}"])
        #subprocess.run([r" C:\Users\gs66c235\AppData\Local\miniconda3\envs\astropix\python.exe",r".\main.py", "-x", "astep", "-y", "quadchip_allOff_Optimized_2","-c","4","-T","30","--vinj",f"{inj}","-i","0",f"{chip}",f"{r}",f"{c}","-o",f"data/2026.10.21_AdditionalTesting/30sInj{inj}_Direct_Col3_Row{r}"])
        #subprocess.run(["powershell.exe", "-ExecutionPolicy", "Bypass", "-File", "run_main.ps1", '-x', 'astep', '-y', 'quadchip_allOff_Optimized', "-c", "4", '-T', "0.5", "-i", "0", f"{chip}", f"{r}", f"{c}"])
