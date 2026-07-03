# Minimal constraint for a stand-alone nn_top synthesis check (clock only).
# This is the single line the assignment asks for; use basys3.xdc for hardware.
create_clock -period 10.000 -name sys_clk [get_ports clk]   ;# 100 MHz
