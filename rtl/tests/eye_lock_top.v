// eye_lock_top -- bench top: serdes_prbs_gen -> serdes_prbs_chk -> serdes_eye_mon
// with one invertible word on the line. PRBS-7, dwell 32.
module eye_lock_top (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        start,
    input  wire        invert,       // 1: the word on the line this clock is inverted
    output wire        chk_locked,
    output wire        busy,
    output wire        done,
    output wire        invalid,
    output wire [31:0] err_cnt,
    output wire [31:0] bit_cnt
);
    wire [15:0] tx_word, rx_word;
    wire        word_valid;
    wire [4:0]  word_err;

    serdes_prbs_gen u_gen (
        .clk(clk), .rst_n(rst_n), .en(1'b1), .sel31(1'b0), .restart(1'b0), .word(tx_word));
    assign rx_word = invert ? ~tx_word : tx_word;

    serdes_prbs_chk u_chk (
        .clk(clk), .rst_n(rst_n), .en(1'b1), .sel31(1'b0), .clear(1'b0),
        .rx_word(rx_word), .locked(chk_locked), .word_err(word_err), .word_valid(word_valid));

    serdes_eye_mon u_eye (
        .clk(clk), .rst_n(rst_n), .start(start), .dwell(16'd32),
        .chk_locked(chk_locked), .word_valid(word_valid), .word_err(word_err),
        .busy(busy), .done(done), .invalid(invalid), .err_cnt(err_cnt), .bit_cnt(bit_cnt));
endmodule
