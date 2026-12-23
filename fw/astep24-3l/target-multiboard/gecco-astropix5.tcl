## Load main functions
source ../flow.tcl

## AstroPix5 single chip carrier (astropix-pcbs/AstroPix5, J3 pcie_GECCO)
## Clk20_Ext (20 MHz) is driven differentially from FPGA on FMC LA14 (J22/H22).
## AstroPix5 only has single ended chip config pins, so CONFIG_SE is not needed
run_bit     astropix-nexys     5          {SINGLE_LAYER}          [list $firmware_dir/../common/astep24_3layers_constraints.xdc.tcl $firmware_dir/constraints.tcl $firmware_dir/constraints_impl.tcl ]
