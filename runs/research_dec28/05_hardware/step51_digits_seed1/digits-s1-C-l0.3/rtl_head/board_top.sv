module board_top(input wire clk, button_n, uart_rx_pin, output wire uart_tx_pin);
  icebreaker_top #(.IN(192), .K(10), .SW(7), .CW(4)) board (.clk(clk), .button_n(button_n), .uart_rx_pin(uart_rx_pin), .uart_tx_pin(uart_tx_pin));
endmodule
