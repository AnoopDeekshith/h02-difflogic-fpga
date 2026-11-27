// Gray-coded counter variant of rtl/uart.sv (step 4.11 experiment).
// Identical UART 8N1 behaviour; only the bit-timer registers are stored in
// Gray code (one register bit changes per count). bit_index and bits_left stay
// binary so that only the three counters ranked in step 4.11 change.
// Module names differ from rtl/uart.sv so both can be simulated together;
// instance and register names are kept for the activity scripts.
module uart_rx_gray #(
    parameter integer CLKS_PER_BIT = 104
) (
    input wire clk, rst, rx,
    output reg [7:0] data,
    output reg valid, error
);
    localparam integer TW = $clog2(CLKS_PER_BIT);
    localparam IDLE=0, START=1, DATA=2, STOP=3, RECOVER=4;
    localparam [TW-1:0] HALF_B = CLKS_PER_BIT/2 - 1;
    localparam [TW-1:0] FULL_B = CLKS_PER_BIT - 1;
    localparam [TW-1:0] HALF_G = HALF_B ^ (HALF_B >> 1);
    localparam [TW-1:0] FULL_G = FULL_B ^ (FULL_B >> 1);
    function automatic [TW-1:0] gray_dec(input [TW-1:0] g);
        reg [TW-1:0] b;
        integer i;
        begin
            b[TW-1] = g[TW-1];
            for (i = TW-2; i >= 0; i = i - 1) b[i] = b[i+1] ^ g[i];
            b = b - 1'b1;
            gray_dec = b ^ (b >> 1);
        end
    endfunction
    (* async_reg = "true" *) reg rx_meta, rx_sync;
    reg [2:0] state;
    reg [TW-1:0] timer;     // Gray code; gray(0) == 0
    reg [2:0] bit_index;
    reg [7:0] shift;
    always @(posedge clk) begin
        if (rst) begin
            rx_meta <= 1; rx_sync <= 1;
        end else begin
            rx_meta <= rx; rx_sync <= rx_meta;
        end
        valid <= 0;
        error <= 0;
        if (rst) begin
            state <= IDLE; timer <= 0; bit_index <= 0;
            shift <= 0; data <= 0;
        end else case (state)
            IDLE: if (!rx_sync) begin
                timer <= HALF_G; state <= START;
            end
            START: if (timer != 0) timer <= gray_dec(timer);
                else if (rx_sync) begin state <= IDLE; error <= 1; end
                else begin
                    timer <= FULL_G; bit_index <= 0; state <= DATA;
                end
            DATA: if (timer != 0) timer <= gray_dec(timer);
                else begin
                    shift[bit_index] <= rx_sync;
                    timer <= FULL_G;
                    if (bit_index == 7) state <= STOP;
                    else bit_index <= bit_index + 1'b1;
                end
            STOP: if (timer != 0) timer <= gray_dec(timer);
                else if (rx_sync) begin
                    data <= shift; valid <= 1; state <= IDLE;
                end else begin error <= 1; state <= RECOVER; end
            RECOVER: if (rx_sync) state <= IDLE;
            default: state <= IDLE;
        endcase
    end
endmodule

module uart_tx_gray #(
    parameter integer CLKS_PER_BIT = 104
) (
    input wire clk, rst,
    input wire [7:0] data,
    input wire valid,
    output wire ready,
    output wire tx
);
    localparam integer TW = $clog2(CLKS_PER_BIT);
    localparam [TW-1:0] FULL_B = CLKS_PER_BIT - 1;
    localparam [TW-1:0] FULL_G = FULL_B ^ (FULL_B >> 1);
    function automatic [TW-1:0] gray_dec(input [TW-1:0] g);
        reg [TW-1:0] b;
        integer i;
        begin
            b[TW-1] = g[TW-1];
            for (i = TW-2; i >= 0; i = i - 1) b[i] = b[i+1] ^ g[i];
            b = b - 1'b1;
            gray_dec = b ^ (b >> 1);
        end
    endfunction
    reg [TW-1:0] timer;     // Gray code; gray(0) == 0
    reg [3:0] bits_left;
    reg [9:0] shift;
    assign ready = (bits_left == 0);
    assign tx = ready ? 1'b1 : shift[0];
    always @(posedge clk) begin
        if (rst) begin timer <= 0; bits_left <= 0; shift <= 10'h3ff; end
        else if (ready) begin
            if (valid) begin
                shift <= {1'b1, data, 1'b0};
                bits_left <= 10; timer <= FULL_G;
            end
        end else if (timer != 0) timer <= gray_dec(timer);
        else begin
            timer <= FULL_G;
            shift <= {1'b1, shift[9:1]};
            bits_left <= bits_left - 1'b1;
        end
    end
endmodule
