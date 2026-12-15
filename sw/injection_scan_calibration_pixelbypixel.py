"""
Test program to run the A-STEP test bench.

Author: Kavic Kumar, kavic.r.kumar@nasa.gov
Modified from injection.py written by Adrien Laviron, adrien.laviron@nasa.gov
"""
import argparse
import asyncio
from bitstring import BitArray
import os
import sys
import time
import numpy as np

# Logging stuff
import logging

# AstroPix drivers
from astropixrun import AstropixRun

#import drivers.astep.serial
#import drivers.astropix.decode
#import drivers.boards




#######################################################
#################### MAIN FUNCTION ####################


async def main(args):
    arun = AstropixRun(args.fpgaxml)
    # Open connexion to FPGA board
    await arun.open_fpga() # Gecco or CMOD selected from the fpgaxml config file
    await arun.fpga_configure_clocks()
    arun.load_yaml(args.yaml, args.chipsPerRow)
    await arun.fpga_configure_autoread_keepalive()

    # Setup chip geometry
    chipversion = arun.config.find("chipversion").attrib["value"]
    if chipversion == 3: n_rows, n_cols = 35, 35
    if chipversion == 4: n_rows, n_cols = 13, 16
    if chipversion == 5: n_rows, n_cols = 34, 36
    first_col = 3 if chipversion==3 else 0

    # Gather inactive pixels
    noinjpix = []
    for layer in range(args.layers):
        for chip in range(max(args.chipsPerRow)):
            for col in range(n_cols):
                for row in range(n_rows):
                    if not(arun.boardDriver.asics[layer].is_pixel_enabled(chip=chip, col=col, row=row)):
                        noinjpix.append((layer, chip, col, row))
                    arun.boardDriver.asics[layer].disable_pixel(chip=chip, col=col, row=row)
            logger.info(f"Layer {layer} chip {chip}: {len(noinjpix)} cumulative non-injected pixels")

    # Turn off all chips to start with
    await arun.chips_reset_configure()
    await arun.buffer_flush()

    # Iterate over injection runs
    try:
        # Iterate over injection voltages here
        #for vinj in [100, 150, 200, 300, 500, 700, 900, 1500]:
        #for vinj in np.arange(25,1500,25):
        for vinj in [600]:
            ofile = open("{}_{}mV.bin".format(args.outputPrefix, vinj), "wb")
            '''
            for layer in range(args.layers):
                for chip in range(max(args.chipsPerRow)):
                    await arun.init_injection(layer=layer, chip=chip, inj_voltage=vinj)
            '''

            # Iterate over columns here
            #for chip in range(max(args.chipsPerRow)):
            for chip in [0]:
                #for col in range(first_col, n_cols):
                for col in [3]:
                    start_time = time.perf_counter()
                    # Iterate over rows here
                    for row in range(n_rows):
                        # Iterate over layers
                        await arun.boardDriver.layersSelectSPI(flush=True)
                        for layer in range(args.layers):
                            # Initialize injector
                            await arun.init_injection(layer=layer, chip=chip, inj_voltage=vinj)
                            # Enable injection in row of set chip and layer
                            arun.boardDriver.asics[layer].enable_inj_row(chip=chip, row=row)
                            # Enable injection in col of set chip and layer
                            arun.boardDriver.asics[layer].enable_inj_col(chip=chip, col=col)
                            # Enable pixel
                            if (layer, chip, col, row) not in noinjpix:
                                arun.boardDriver.asics[layer].enable_pixel(chip=chip, col=col, row=row)
                            # Update Config File
                            await arun.boardDriver.writeSPIAsicConfig(lane=layer, targetChip=chip)
                        await arun.boardDriver.layersDeselectSPI(flush=True)

                           

                        fpga_ts = await arun.boardDriver.rfg.read_layers_fpga_timestamp_counter(count= arun.boardDriver.fpgaTimeStampBytesCount)
                        logger.info(f"FPGA_TS={fpga_ts}: Injecting {vinj} mV in chip {chip} row {row} column {col} of each layer")
   
                        end_time = float("inf") if args.runTime is None else time.time() + args.runTime
                        run = time.time() < end_time
   
                        await arun.chips_enable_readout()
                        await arun.start_injection()
                       
                        while run:
                            try:
                                # Read data
                                buff, readout = await arun.get_readout()
                                # Output data
                                if buff > 0:
                                    ofile.write(readout)
                                print(f"  {buff:05d}  ", end="\r")
                                # Check time
                                run = time.time() < end_time
                            except (KeyboardInterrupt, asyncio.CancelledError):
                                logger.info("[Ctrl+C] while in main loop - exiting.")
                                raise KeyboardInterrupt
                       
                        await arun.stop_injection()
                        await arun.chips_disable_readout()
                        logger.info(f"Last buffer size: {buff:05d}")

                        for layer in range(args.layers):
                            arun.boardDriver.asics[layer].disable_inj_col(chip=chip, col=col)
                            arun.boardDriver.asics[layer].disable_inj_row(chip=chip, row=row)
                            arun.boardDriver.asics[layer].disable_pixel(chip=chip, col=col, row=row)

                    end_time = time.perf_counter()
                    print(f'Time is: {end_time - start_time}')

            ofile.close()

    except (KeyboardInterrupt, asyncio.CancelledError):
        logger.info("[Ctrl+C] detected - closing cleanly.")
   
    await arun.fpga_close_connection()




#######################################################
#################### TOP LEVEL ########################

if __name__ == "__main__":
    start_time = time.strftime("%Y%m%d-%H%M%S")
    parser = argparse.ArgumentParser(
        description="Runs injector on all chips, one column at a time. All lanes run in parallel.",
        formatter_class=argparse.RawTextHelpFormatter,  # allow formatting of the epilog
        epilog="""""",
    )

    # Options related to outputs
    parser.add_argument(
        "-o",
        "--outputPrefix",
        type=str,
        default="{0}{1}data{1}".format(
            os.getcwd(), os.path.sep
        ),
        help="Path to and beginning of the name of the data file(s) and log file, default: data/YYYYMMDD-HHMMSS",
    )

    # Options related to software run settings
    parser.add_argument(
        "-L",
        "--loglevel",
        type=str,
        choices=["D", "I", "E", "W", "C"],
        action="store",
        default="I",
        help="Set loglevel used. Options: D - debug, I - info, E - error, W - warning, C - critical. DEFAULT: I",
    )
    parser.add_argument(
        "-T",
        "--runTime",
        type=float,
        action="store",
        default=30,
        help="Maximum run time (in seconds) for one column and one injection voltage. Default: 30 (run until user CTL+C)",
    )

    # Options related to Setup / Configuration of system
    parser.add_argument(
        "-x",
        "--fpgaxml",
        type=str,
        default="gecco",
        help="filepath (in scripts/config/ directory) .xml file containing fpga configuration. \
                                Default: config/gecco.xml (default parameters for the Gecco board)",
    )
    parser.add_argument(
        "-y",
        "--yaml",
        action="store",
        required=False,
        type=str,
        default=["quadchip_allOff"],
        nargs="+",
        help="filepath (in scripts/config/ directory) .yml file containing chip configuration. \
                                One file must be passed for each layer, from layer #0 to layer #2. \
                                Default: config/quadChip_allOff (All pixels off, only fisrt layer is configured)",
    )
    #parser.add_argument(
        #"-l",
        #"--layers",
        #action="store",
        #required=False,
        #type=int,
        #default=1,
        #help="Layers to run injection scan on \
                                #Default: 1 (only layer 0)",
    #)
    parser.add_argument(
        "-c",
        "--chipsPerRow",
        action="store",
        required=False,
        type=int,
        default=[4],
        nargs="+",
        help="Number of chips per SPI bus to enable. Can provide a single number or one number per bus. Default: 4",
    )

    args = parser.parse_args()

    if args.outputPrefix==f"{os.getcwd()}{os.path.sep}data{os.path.sep}":
        args.outputPrefix=args.outputPrefix+start_time
    else:
        args.outputPrefix=f"{args.outputPrefix}_{start_time}"

    # Define the loglevel
    ll = args.loglevel
    if ll == "D":
        loglevel = logging.DEBUG  ## DAN - not working! Causes runs to crash and read in tons of railed buffers after the alloted time???
    elif ll == "I":
        loglevel = logging.INFO
    elif ll == "E":
        loglevel = logging.ERROR
    elif ll == "W":
        loglevel = logging.WARNING
    elif ll == "C":
        loglevel = logging.CRITICAL
    logname = args.outputPrefix + "_run.log"
    formatter = logging.Formatter(
        "%(asctime)s:%(msecs)d.%(name)s.%(levelname)s:%(message)s"
    )

    # Richard 17/11/25 Create Loggin File Handle, make sure containing folder exists
    os.makedirs(os.path.dirname(os.path.abspath(logname)), exist_ok=True)
    fh = logging.FileHandler(logname)
    fh.setFormatter(formatter)
    sh = logging.StreamHandler()
    sh.setFormatter(formatter)
    logging.getLogger().addHandler(sh)
    logging.getLogger().addHandler(fh)
    logging.getLogger().setLevel(loglevel)
    global logger
    logger = logging.getLogger(__name__)
    logger.info("Setup logger")

    # Layer counting begins at 0.
    # Make sure config arguments make sense
    if len(args.yaml) > len(args.chipsPerRow):
        if len(args.chipsPerRow) > 1:
            logger.warning(
                f"Number of chips per row not provided for every layer - default to {args.chipsPerRow[0]} for all {len(args.yaml)} layers."
            )
        args.chipsPerRow = [args.chipsPerRow[0]] * len(args.yaml)
    elif len(args.yaml) < len(args.chipsPerRow):
        raise ValueError(
            "You need to provide one yaml configuration file for every chipsPerRow argument."
        )

    #args.yaml = ["quadchip_allOff" for _ in range(args.layers)]
    #args.chipsPerRow = [args.chipsPerRow for _ in range(args.layers)]
    args.layers = len(args.yaml)
    pathdelim = os.path.sep  # determine if Mac or Windows separators in path name    
    # Sanitizing args.fpgaxml
    args.fpgaxml = os.getcwd() + pathdelim + "scripts" + pathdelim + "config" + pathdelim + args.fpgaxml + ".xml"
    assert os.path.exists(args.fpgaxml), f"FPGA config file {args.fpgaxml} not found"
    # Sanitizing args.yaml
    args.yaml = [
        os.getcwd()
        + pathdelim
        + "scripts"
        + pathdelim
        + "config"
        + pathdelim
        + y
        + ".yml"
        for y in args.yaml
    ]  # Define YAML path variables
    for y in args.yaml:
        assert os.path.exists(y) , f"Config File {y} was not found, pass the name of a config file from the scripts/config folder"


    try:
        asyncio.run(main(args))
        logger.info("Finished Main")

    except KeyboardInterrupt:
        logger.info("Stopping due to CTRL-C")
        sys.exit(-1)
    except Exception as e:
        logger.error(f"Error during main: {e}")