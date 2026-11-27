// Step 4.11 lockstep equivalence: binary-counter and Gray-counter UART boards
// receive the same serial stimulus. Every clock, the TX pins must be identical,
// every Gray counter decoded to binary must equal the binary design's counter,
// and all other adapter/UART state must match. Stimulus follows rtl/tb_uart.sv:
// noise, truncated-header and truncated-image timeouts, a framing error, reset
// during a request, then N images with small baud errors at the real divider.
// Define REAL_TIMEOUT to use the hardware 3,000,000-cycle timeout (one
// truncated header only); otherwise TIMEOUT_CYCLES = CPB*40 as in tb_uart.sv.
`timescale 1ns/1ps
`include "uart.sv"
`include "dlgn_uart.sv"
`include "uart_gray.sv"
`include "dlgn_uart_gray.sv"
module tb_gray_lockstep;
    `include "uart_params.svh"
    localparam INPUT_BYTES=(IN+7)/8;
`ifdef REAL_TIMEOUT
    localparam TIMEOUT_CYCLES=3000000;
`else
    localparam TIMEOUT_CYCLES=CPB*40;
`endif
    reg clk=0, rst=1, rx=1;
    wire tx_b, tx_g;
    reg [IN-1:0] xmem [N];
    integer cycles=0, compared=0, timeouts_b=0, timeouts_g=0, tx_edges=0;
    integer max_idle=0;
    reg tx_prev=1;

    icebreaker_top #(.IN(IN), .K(K), .SW(SW), .CW(CW),
        .CLKS_PER_BIT(CPB), .RX_TIMEOUT_CYCLES(TIMEOUT_CYCLES)) bin (
        .clk(clk), .button_n(~rst), .uart_rx_pin(rx), .uart_tx_pin(tx_b));
    icebreaker_top_gray #(.IN(IN), .K(K), .SW(SW), .CW(CW),
        .CLKS_PER_BIT(CPB), .RX_TIMEOUT_CYCLES(TIMEOUT_CYCLES)) gray (
        .clk(clk), .button_n(~rst), .uart_rx_pin(rx), .uart_tx_pin(tx_g));
    always #5 clk=~clk;

    function automatic [31:0] g2b(input [31:0] g, input integer w);
        reg [31:0] b;
        begin
            b = 0;
            b[w-1] = g[w-1];
            for (integer i = w-2; i >= 0; i = i - 1) b[i] = b[i+1] ^ g[i];
            g2b = b;
        end
    endfunction

    localparam integer RTW = $bits(bin.adapter.receiver.timer);
    localparam integer TTW = $bits(bin.adapter.transmitter.timer);
    localparam integer ITW = $bits(bin.adapter.idle_count);

    // Sample between edges, after all registers have updated.
    always @(negedge clk) begin
        cycles <= cycles + 1;
        if (tx_b !== tx_g)
            $fatal(1, "cycle %0d: TX differs (binary %b, gray %b)", cycles, tx_b, tx_g);
        if (32'(bin.adapter.idle_count) !== g2b(32'(gray.adapter.idle_count), ITW))
            $fatal(1, "cycle %0d: idle_count %0d vs gray-decoded %0d", cycles,
                   bin.adapter.idle_count, g2b(32'(gray.adapter.idle_count), ITW));
        if (32'(bin.adapter.receiver.timer) !== g2b(32'(gray.adapter.receiver.timer), RTW))
            $fatal(1, "cycle %0d: rx timer %0d vs gray-decoded %0d", cycles,
                   bin.adapter.receiver.timer, g2b(32'(gray.adapter.receiver.timer), RTW));
        if (32'(bin.adapter.transmitter.timer) !== g2b(32'(gray.adapter.transmitter.timer), TTW))
            $fatal(1, "cycle %0d: tx timer %0d vs gray-decoded %0d", cycles,
                   bin.adapter.transmitter.timer, g2b(32'(gray.adapter.transmitter.timer), TTW));
        if ({bin.reset_pipe, bin.adapter.state, bin.adapter.input_index, bin.adapter.reply_index,
             bin.adapter.core_valid, bin.adapter.image, bin.adapter.core_image, bin.adapter.reply,
             bin.adapter.receiver.state, bin.adapter.receiver.bit_index, bin.adapter.receiver.shift,
             bin.adapter.receiver.data, bin.adapter.receiver.valid, bin.adapter.receiver.error,
             bin.adapter.receiver.rx_sync, bin.adapter.transmitter.bits_left,
             bin.adapter.transmitter.shift} !==
            {gray.reset_pipe, gray.adapter.state, gray.adapter.input_index, gray.adapter.reply_index,
             gray.adapter.core_valid, gray.adapter.image, gray.adapter.core_image, gray.adapter.reply,
             gray.adapter.receiver.state, gray.adapter.receiver.bit_index, gray.adapter.receiver.shift,
             gray.adapter.receiver.data, gray.adapter.receiver.valid, gray.adapter.receiver.error,
             gray.adapter.receiver.rx_sync, gray.adapter.transmitter.bits_left,
             gray.adapter.transmitter.shift})
            $fatal(1, "cycle %0d: non-counter state differs", cycles);
        compared <= compared + 1;
        if (bin.adapter.idle_count > max_idle) max_idle <= bin.adapter.idle_count;
        if (tx_b !== tx_prev) tx_edges <= tx_edges + 1;
        tx_prev <= tx_b;
    end
    // Count timeout aborts actually taken by each design (HEAD1/PAYLOAD -> HEAD0).
    always @(posedge clk) begin
        if (!bin.adapter.rst && (bin.adapter.state == 1 || bin.adapter.state == 2) &&
            bin.adapter.idle_count == TIMEOUT_CYCLES-1) timeouts_b <= timeouts_b + 1;
        if (!gray.adapter.rst && (gray.adapter.state == 1 || gray.adapter.state == 2) &&
            gray.adapter.idle_count == gray.adapter.TIMEOUT_G) timeouts_g <= timeouts_g + 1;
    end

    task automatic send_byte(input reg [7:0] value, input integer delta=0,
                             input reg good_stop=1);
        @(negedge clk); rx=0;
        repeat(CPB+delta) @(negedge clk);
        for (integer b=0; b<8; b=b+1) begin
            rx=value[b]; repeat(CPB+delta) @(negedge clk);
        end
        rx=good_stop;
        repeat(CPB+delta) @(negedge clk);
        rx=1;
    endtask
    task automatic reset_boards;
        @(negedge clk); rst=1; rx=1;
        repeat(8) @(negedge clk);
        rst=0;
        repeat(CPB*2) @(negedge clk);
    endtask

    initial begin
        $readmemh("x.hex", xmem);
        reset_boards();
        send_byte(8'h33); send_byte(8'h5a);
        send_byte(8'ha5);                                   // truncated header
        repeat(TIMEOUT_CYCLES+CPB*2) @(negedge clk);
`ifndef REAL_TIMEOUT
        send_byte(8'ha5); send_byte(8'h5a);                 // truncated image
        if (INPUT_BYTES>1) send_byte(8'hff);
        repeat(TIMEOUT_CYCLES+CPB*2) @(negedge clk);
        send_byte(8'ha5); send_byte(8'h5a); send_byte(8'hff, 0, 0);  // framing error
        repeat(CPB*3) @(negedge clk);
        send_byte(8'ha5); send_byte(8'h5a);                 // reset mid-request
        reset_boards();
`endif
        for (integer n=0; n<N; n=n+1) begin
            send_byte(8'ha5); send_byte(8'ha5); send_byte(8'h5a);
            for (integer j=0; j<INPUT_BYTES; j=j+1) begin
                send_byte(8'(xmem[n] >> (8*j)), (CPB>=100) ? (n%3)-1 : 0);
                if (j==0) repeat(CPB*2) @(negedge clk);
            end
            wait(bin.adapter.state == 0 && bin.adapter.transmitter.ready);
            repeat(CPB*2) @(negedge clk);
        end
        repeat(CPB*20) @(negedge clk);
`ifdef REAL_TIMEOUT
        if (timeouts_b != 1 || timeouts_g != 1)
`else
        if (timeouts_b != 2 || timeouts_g != 2)
`endif
            $fatal(1, "Expected timeouts not taken: binary %0d gray %0d", timeouts_b, timeouts_g);
        if (tx_edges == 0) $fatal(1, "No TX activity observed");
        $display("PASS: lockstep %0d cycles, %0d images; TX, decoded counters and state identical; timeouts %0d/%0d; max idle_count %0d; TX edges %0d",
                 compared, N, timeouts_b, timeouts_g, max_idle, tx_edges);
        $finish;
    end
endmodule
