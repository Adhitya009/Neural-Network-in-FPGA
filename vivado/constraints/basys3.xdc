# ============================================================================
# basys3.xdc  -  constraints for nn_demo on the Digilent Basys3 (Artix-7)
# ----------------------------------------------------------------------------
# Use this when nn_demo is the synthesis top (hardware verification, Task 6).
# If you synthesise nn_top directly for a timing/utilisation check only, you
# just need the clock line below (the doc's "one line" requirement).
# ============================================================================

# ---- 100 MHz system clock --------------------------------------------------
set_property -dict { PACKAGE_PIN W5 IOSTANDARD LVCMOS33 } [get_ports clk]
create_clock -period 10.000 -name sys_clk [get_ports clk]   ;# 100 MHz

# ---- slide switches: test-vector index (sw[3:0]) ---------------------------
set_property -dict { PACKAGE_PIN V17 IOSTANDARD LVCMOS33 } [get_ports {sw[0]}]
set_property -dict { PACKAGE_PIN V16 IOSTANDARD LVCMOS33 } [get_ports {sw[1]}]
set_property -dict { PACKAGE_PIN W16 IOSTANDARD LVCMOS33 } [get_ports {sw[2]}]
set_property -dict { PACKAGE_PIN W17 IOSTANDARD LVCMOS33 } [get_ports {sw[3]}]

# ---- push buttons ----------------------------------------------------------
set_property -dict { PACKAGE_PIN U18 IOSTANDARD LVCMOS33 } [get_ports btnC]  ;# reset
set_property -dict { PACKAGE_PIN T18 IOSTANDARD LVCMOS33 } [get_ports btnU]  ;# start

# ---- LEDs: {done, class[1:0]} ----------------------------------------------
set_property -dict { PACKAGE_PIN U16 IOSTANDARD LVCMOS33 } [get_ports {led[0]}]  ;# class[0]
set_property -dict { PACKAGE_PIN E19 IOSTANDARD LVCMOS33 } [get_ports {led[1]}]  ;# class[1]
set_property -dict { PACKAGE_PIN U19 IOSTANDARD LVCMOS33 } [get_ports {led[2]}]  ;# done
