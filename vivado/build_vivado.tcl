# ============================================================================
# build_vivado.tcl  -  reproducible Vivado build for the NN accelerator
# ----------------------------------------------------------------------------
# Creates the project, adds all sources + .mem files + constraints, then runs
# synthesis, implementation and bitstream generation in batch mode.
#
# Run from the project root (the folder that contains src/, weights/, vivado/):
#     vivado -mode batch -source vivado/build_vivado.tcl
#
# Target: Basys3 (xc7a35tcpg236-1). Change PART/board if you use another one.
# After it finishes, the reports and .bit file are under vivado/nn_proj/.
# ============================================================================

set PART   "xc7a35tcpg236-1"
set PROJ   "nn_proj"
set ROOT   [file normalize [file dirname [info script]]/..]
set PDIR   [file join $ROOT vivado $PROJ]

file delete -force $PDIR
create_project $PROJ $PDIR -part $PART -force

# ---- design sources --------------------------------------------------------
add_files [list \
    [file join $ROOT src neuron.v] \
    [file join $ROOT src layer.v]  \
    [file join $ROOT src nn_top.v] \
    [file join $ROOT src nn_demo.v] ]

# ---- memory init files: add so $readmemh can find them ---------------------
# They are referenced by filename only, so make them visible to synth + sim.
add_files [list \
    [file join $ROOT weights weights.mem] \
    [file join $ROOT weights biases.mem]  \
    [file join $ROOT weights test_data.mem] ]
set_property file_type {Memory Initialization Files} \
    [get_files [file join $ROOT weights *.mem]]

# ---- constraints -----------------------------------------------------------
add_files -fileset constrs_1 [file join $ROOT vivado constraints basys3.xdc]

# ---- top module (nn_demo is board-ready; use nn_top for a core-only check) -
set_property top nn_demo [current_fileset]

# ---- simulation sources ----------------------------------------------------
add_files -fileset sim_1 [list \
    [file join $ROOT sim tb_neuron.v] \
    [file join $ROOT sim tb_layer.v] ]

update_compile_order -fileset sources_1

# ---- run the flow ----------------------------------------------------------
launch_runs synth_1 -jobs 4
wait_on_run synth_1
open_run synth_1 -name synth_1

# utilisation + timing metrics (Task 6c)
report_utilization -file [file join $PDIR utilization_synth.rpt]
report_timing_summary -file [file join $PDIR timing_synth.rpt]

launch_runs impl_1 -to_step write_bitstream -jobs 4
wait_on_run impl_1

open_run impl_1
report_utilization      -file [file join $PDIR utilization_impl.rpt]
report_timing_summary   -file [file join $PDIR timing_impl.rpt]

puts "=============================================================="
puts " Build complete."
puts "   Bitstream : $PDIR/${PROJ}.runs/impl_1/nn_demo.bit"
puts "   Reports   : $PDIR/utilization_impl.rpt , timing_impl.rpt"
puts "   Read LUT %% from utilisation, WNS from timing summary."
puts "=============================================================="
