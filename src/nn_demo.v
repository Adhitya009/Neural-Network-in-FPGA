// ============================================================================
// nn_demo.v  -  board-friendly wrapper around nn_top for hardware verification
// ----------------------------------------------------------------------------
// The core nn_top has a 64-bit input port, which is impractical to drive from
// board switches. This wrapper stores the 10 test vectors (from test_data.mem)
// in a small ROM, lets you pick one with 4 slide switches, kicks off inference
// with a push-button, and shows the predicted class + done flag on the LEDs.
//
// Suggested board = Digilent Basys3 (see vivado/constraints/basys3.xdc):
//   sw[3:0]  -> test-vector index (0..9)
//   btnC     -> reset  (active-high button; internally made active-low)
//   btnU     -> start inference (one press = one inference)
//   led[1:0] -> predicted class (0,1,2)
//   led[2]   -> done
//
// Set THIS module as the synthesis top when targeting hardware; use nn_top as
// the top for pure simulation.
// ============================================================================
module nn_demo (
    input  wire       clk,
    input  wire       btnC,      // reset  (active high)
    input  wire       btnU,      // start  (active high)
    input  wire [3:0] sw,        // test-vector index 0..9
    output wire [2:0] led        // {done, class[1:0]}
);

    // ---- reset synchroniser (btnC is async, active-high) -------------------
    reg [1:0] rst_sync;
    always @(posedge clk) rst_sync <= {rst_sync[0], btnC};
    wire rst_n = ~rst_sync[1];

    // ---- start button: synchronise + rising-edge detect --------------------
    reg [2:0] btn_sync;
    always @(posedge clk) begin
        if (!rst_n) btn_sync <= 3'b000;
        else        btn_sync <= {btn_sync[1:0], btnU};
    end
    wire start_pulse = (btn_sync[2:1] == 2'b01);   // 0 -> 1 transition

    // ---- test-vector ROM: 10 rows x (4 features + label) = 50 words ---------
    reg [15:0] test_rom [0:49];
    initial $readmemh("test_data.mem", test_rom, 0, 49);

    // clamp the switch index to the valid 0..9 range
    wire [3:0] idx = (sw > 4'd9) ? 4'd9 : sw;
    wire [7:0] base = idx * 5;      // row start address in the ROM

    // pack the 4 selected features into nn_top's flat input port
    wire [63:0] x_flat = { test_rom[base + 3], test_rom[base + 2],
                           test_rom[base + 1], test_rom[base + 0] };

    // ---- inference core ----------------------------------------------------
    wire [1:0] class_out;
    wire       done;

    nn_top u_nn (
        .clk(clk), .rst_n(rst_n),
        .start(start_pulse),
        .x_flat(x_flat),
        .class_out(class_out),
        .done(done)
    );

    assign led = {done, class_out};

endmodule
