// serdes_cdr_filter -- CDR digital loop filter (proportional + integral), fixed point.
//
// Second-order loop (DR-011, spec/decisions/DR-011-cdr-loop-architecture.md,
// accepted by the operator 2026-12-06 on #134): KP = 8, KI = 1 with FRAC = 6
// fractional bits in the integrator (frequency step 2^-FRAC = 1/64 LSB per
// vote), the integral path updated once per DECIM = 16 accepted words, FMAX
// unchanged. The integral path carries the ppm offset while KP stays at the
// dither-friendly value; without the fractional bits KI = 1 is unstable
// (DR-011 E1), so that combination is refused at elaboration.
//
// Input `corr` (signed 6 b, serdes_cdr_pd) is applied once per accepted word
// (en && !hold && corr_valid), at the 625 MHz word rate:
//   acc  <- acc + corr ; cnt <- cnt + 1              vote accumulator, group count
//   if cnt reaches DECIM (this word closes the group):
//       fint <- sat( fint + KI * acc , +-(FMAX << FRAC) )     integral path
//       acc <- 0 ; cnt <- 0
//   phase <- phase + KP * corr + (fint_old >> FRAC)  (mod 2^14) phase accumulator
//   pi_code = phase[13:7]                               7-bit phase-interpolator code
// fint is the integrator in 2^-FRAC LSB units (17 b signed at FRAC = 6). The integral
// path is a two-stage pipeline behind the vote sum, so fint_old, the frequency the
// phase accumulator adds, is the integrator as it was three clocks earlier: a group's
// integral step first reaches the phase accumulator three clocks after the
// group-closing word (the boundary rule; test_cdr.py pins it). The integrator adder
// is thereby kept out of the phase adder's path.
// phase wraps modulo one 5 GHz clock period (half-rate: 2 UI), so the 128 PI
// codes cover 360 deg. One phase LSB = 1/16384 clock period. A frequency offset
// of f ppm moves the data phase by 16 UI * f * 1e-6 per word = 0.131 * f phase
// LSB per word, so +-300 ppm (R13) needs |fint >> FRAC| ~ 39 LSB; FMAX = 1023
// covers about +-7800 ppm.
// `freq_o` is the whole-LSB frequency the phase accumulator adds (fint >>
// FRAC, arithmetic). `freq_sat` is high while the integrator is clamped.
// `hold` freezes both accumulators and the group count. `clear` resets phase to
// PHASE_INIT (mid-scale), the integrator, the vote accumulator and the group
// count. Reset value is the same. Bit-exact against rtl/tests/serdes_ref.py.
//
// Pipelined for the 1.6 ns word clock (DR-005 option 1, issue #36). The
// arithmetic is unchanged; only WHEN each result appears moves:
//   F1  vote accumulation and group count; the low half of the phase increment
//       t = KP*corr + freq_o (freq_o as it stands at the start of the word)
//   A   integrator low 11 bits: fr[10:0] + (KI*acc)[10:0], carry registered
//   B   integrator top bits (a +-1 toggle) and the clamp; fr and freq_sat land
//   F2  low 7 phase bits += t[6:0] (carry registered); t's high half
//   F3  high 7 phase bits (= pi_code) += t[13:7] + carry          -> pi_code at +3
// pi_code and freq_o are the model's values delayed by 2 clocks (the integral
// path's stages A and B advance every clock, whether or not later words are
// accepted, and so does the model's pipeline). A `hold` takes effect on words
// not yet accepted by F1; words already in flight still land; `clear` flushes
// everything. Parameters: KI 0 or 1; FRAC >= 1 when KI = 1; DECIM 2..64 (with
// DECIM = 1 the next group's stage A would share a cycle with this group's
// stage B).
module serdes_cdr_filter #(
    parameter KP = 8,                          // proportional gain, phase LSB per vote
    parameter KI = 1,                          // integral gain: KI * 2^-FRAC frequency LSB per vote (0 or 1)
    parameter signed [10:0] FMAX = 11'sd1023,  // frequency clamp, whole LSB (fint clamps at FMAX << FRAC)
    parameter FRAC = 6,                        // integrator fractional bits (DR-011 region 3..8)
    parameter DECIM = 16,                      // integral path updated once per DECIM accepted words
    parameter [13:0] PHASE_INIT = 14'h2000
) (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        clear,
    input  wire        en,              // cdr_en
    input  wire        hold,
    input  wire        corr_valid,
    input  wire signed [5:0] corr,
    output wire [6:0]  pi_code,
    output wire signed [10:0] freq_o,   // integrator, whole LSB (the phase addend)
    output reg         freq_sat
);
    localparam FW  = 11 + FRAC;              // integrator width, bits
    localparam TB  = FW - 11;                // integrator bits above stage A
    localparam TBW = (TB > 0) ? TB : 1;      // ... as a width (FRAC = 0 compiles, the check below refuses it)
    localparam VCW = (DECIM > 1) ? $clog2(DECIM) : 1;
    localparam integer LIM = FMAX * (1 << FRAC);          // clamp, in 2^-FRAC LSB units
    localparam [FW-1:0] LIM_V  = LIM;                      // ... as the FW-bit two's-complement load value
    localparam [FW-1:0] NLIM_V = -LIM;
    localparam [TBW-1:0] T_TH   = LIM_V  >> 11;           // clamp values split as stage A / B see them:
    localparam [TBW-1:0] T_THM1 = T_TH - 1;               // top = value >> 11, low 11 bits
    localparam [TBW-1:0] T_TL   = NLIM_V >> 11;
    localparam [TBW-1:0] T_TLP1 = T_TL + 1;
    localparam [10:0]   L_HI   = LIM_V[10:0];
    localparam [10:0]   L_LO   = NLIM_V[10:0];

    reg [6:0] ph_hi, ph_lo;             // phase = {ph_hi, ph_lo}
    reg signed [FW-1:0] fr;             // fint: integrator, 2^-FRAC LSB units, |fr| <= LIM
    reg signed [11:0] va;               // vote accumulator: sum of the current group's corr (|.| <= 16*DECIM)
    reg [VCW-1:0] vc;                   // accepted words in the current group
    reg signed [11:0] vg;               // F1 -> A: the group sum at the closing word
    reg                vb;              // F1 -> A: that word closed a group
    reg [10:0]         fa;              // A -> B: low 11 bits of fr + KI*vg
    reg                fc;              // A -> B: carry out of that sum
    reg                vsg;             // A -> B: sign of KI*vg
    reg                v3;              // A -> B valid
    // phase increment t = KP*corr + freq_o, built in two halves
    reg [6:0]  tl_r;                    // F1 -> F2: t[6:0]
    reg        tc_r;                    // F1 -> F2: carry out of t[6:0]
    reg signed [10:0] tf_r;             // F1 -> F2: old freq_o (for t's high half)
    reg  [5:0] tk_r;                    // F1 -> F2: corr
    reg  [6:0] th_r;                    // F2 -> F3: t[13:7]
    reg        pc_r;                    // F2 -> F3: carry out of ph_lo + t[6:0]
    reg        v1, v2;
    reg signed [13:0] kc;               // KP*corr, truncated
    reg  [7:0] t_lo, lo_sum;

    assign pi_code = ph_hi;
    assign freq_o  = fr[FW-1:FRAC];

    wire acc = en && !hold && corr_valid;

    // a[11:6] : a[5:0] + b (6 b signed): the low 6 bits add; the upper 6 bits
    // move by (carry - sign of b) in {-1, 0, +1} through flop-only toggle
    // masks, so the late carry sees two gates.
    function [11:0] addcs(input [5:0] ah, input [5:0] al, input [5:0] b);
        reg [5:0] fs;
        reg [5:0] gg, pp, tp, tm, nh;
        reg       c6, bs, dp, dm;
        integer   i;
        begin
            fs = al + b;
            gg = al & b;
            pp = al | b;
            c6 = gg[5] | (pp[5] & gg[4]) | (pp[5] & pp[4] & gg[3]) |
                 (pp[5] & pp[4] & pp[3] & gg[2]) | (pp[5] & pp[4] & pp[3] & pp[2] & gg[1]) |
                 (pp[5] & pp[4] & pp[3] & pp[2] & pp[1] & gg[0]);
            bs = b[5];
            dp = c6 & ~bs;
            dm = ~c6 & bs;
            for (i = 0; i < 6; i = i + 1) begin
                tp[i] = (i == 0) ? 1'b1 : (&(ah | (6'h3F << i)));
                tm[i] = (i == 0) ? 1'b1 : ~(|(ah & ~(6'h3F << i)));
                nh[i] = ah[i] ^ ((dp & tp[i]) | (dm & tm[i]));
            end
            addcs = {nh, fs};
        end
    endfunction

    // carry out of a 6-bit unsigned add, as a parallel prefix
    function co6(input [5:0] a, input [5:0] b);
        reg [5:0] gg, pp;
        begin
            gg = a & b;
            pp = a | b;
            co6 = gg[5] | (pp[5] & gg[4]) | (pp[5] & pp[4] & gg[3]) |
                  (pp[5] & pp[4] & pp[3] & gg[2]) | (pp[5] & pp[4] & pp[3] & pp[2] & gg[1]) |
                  (pp[5] & pp[4] & pp[3] & pp[2] & pp[1] & gg[0]);
        end
    endfunction

    wire [11:0] va_n = addcs(va[11:6], va[5:0], corr[5:0]);
    wire        close = (vc == DECIM - 1);             // this accepted word completes a group

    // stage A: fr[10:0] + st[10:0]; low 6 bits ripple, upper 5 bits carry-selected on c6
    wire [11:0] st = KI ? vg : 12'd0;
    wire [5:0] sa_l  = fr[5:0] + st[5:0];
    wire [5:0] sa_h0 = fr[10:6] + st[10:6];            // c6 = 0
    wire [5:0] sa_h1 = fr[10:6] + st[10:6] + 6'd1;     // c6 = 1
    wire       c6    = co6(fr[5:0], st[5:0]);
    wire [4:0] sa_h  = c6 ? sa_h1[4:0] : sa_h0[4:0];
    wire       c11   = c6 ? sa_h1[5] : sa_h0[5];

    // stage B: top bits of fr move by -1/0/+1 (carry - sign of st) through toggle masks,
    // then the clamp. The overflow decision is taken from the registered operands, in
    // parallel with the toggle: with |fr| <= LIM only the top value next to a clamp
    // edge can cross it, and the low 11 bits decide the +-1 cases.
    wire        inc = fc & ~vsg;
    wire        dec = ~fc & vsg;
    wire        d0  = ~inc & ~dec;
    wire [TBW-1:0] t  = fr >> 11;
    wire [TBW:0]  fh = {t[TBW-1], t};
    wire [TBW:0]  sb;
    genvar gi;
    generate
        for (gi = 0; gi <= TBW; gi = gi + 1) begin : g_sb
            wire tp = (gi == 0) ? 1'b1 : &(fh | ({(TBW + 1){1'b1}} << gi));
            wire tm = (gi == 0) ? 1'b1 : ~(|(fh & ~({(TBW + 1){1'b1}} << gi)));
            assign sb[gi] = fh[gi] ^ ((inc & tp) | (dec & tm));
        end
    endgenerate
    wire eTH   = (t == T_TH);
    wire eTHM1 = (t == T_THM1);
    wire eTL   = (t == T_TL);
    wire eTLP1 = (t == T_TLP1);
    wire fa_c  = (fa > L_HI);                           // low bits above the +clamp's low bits
    wire fa_z  = (fa < L_LO);                           // low bits below the -clamp's low bits
    wire over_p = (eTH & inc) | ((eTH & d0 | eTHM1 & inc) & fa_c);
    wire over_n = (eTL & dec) | ((eTL & d0 | eTLP1 & dec) & fa_z);

`ifndef SYNTHESIS
    initial begin
        if (KI < 0 || KI > 1) begin
            $display("serdes_cdr_filter: KI must be 0 or 1 (got %0d)", KI); $finish;
        end
        if (KI == 1 && FRAC < 1) begin
            $display("serdes_cdr_filter: KI=1 with FRAC=0 is the unstable integer-resolution loop (DR-011 E1): refused"); $finish;
        end
        if (DECIM < 2 || DECIM > 64) begin
            $display("serdes_cdr_filter: DECIM must be 2..64 (got %0d)", DECIM); $finish;
        end
        if (FMAX < 1 || FMAX > 1023) begin
            $display("serdes_cdr_filter: FMAX must be 1..1023 whole LSB (got %0d)", FMAX); $finish;
        end
    end
`endif

    always @(posedge clk) begin
        if (!rst_n || clear) begin
            ph_hi <= PHASE_INIT[13:7]; ph_lo <= PHASE_INIT[6:0];
            fr <= {FW{1'b0}}; freq_sat <= 1'b0;
            va <= 12'sd0; vc <= {VCW{1'b0}}; vg <= 12'sd0; vb <= 1'b0;
            fa <= 11'sd0; fc <= 1'b0; vsg <= 1'b0; v3 <= 1'b0;
            tl_r <= 7'd0; tc_r <= 1'b0; tf_r <= 11'sd0; tk_r <= 6'd0;
            th_r <= 7'd0; pc_r <= 1'b0; v1 <= 1'b0; v2 <= 1'b0;
        end else begin
            // F1
            v1 <= acc;
            if (acc) begin
                va <= close ? 12'sd0 : va_n;
                vc <= close ? {VCW{1'b0}} : vc + 1'b1;
                vg <= va_n; vb <= close;
                kc = KP * corr;
                t_lo = {1'b0, kc[6:0]} + {1'b0, freq_o[6:0]};
                tl_r <= t_lo[6:0]; tc_r <= t_lo[7];
                tf_r <= freq_o; tk_r <= corr;
            end
            // stage A
            v3 <= v1 && vb;
            if (v1 && vb) begin
                {fc, fa} <= {c11, sa_h, sa_l};
                vsg <= st[11];
            end
            // F2
            v2 <= v1;
            if (v1) begin
                lo_sum = {1'b0, ph_lo} + {1'b0, tl_r};
                ph_lo <= lo_sum[6:0];
                pc_r  <= lo_sum[7];
                kc = KP * $signed(tk_r);
                th_r <= kc[13:7] + {{3{tf_r[10]}}, tf_r[10:7]} + {6'd0, tc_r};
            end
            // stage B
            if (v3) begin
                fr <= over_p ? LIM_V : over_n ? NLIM_V : {sb[TBW-1:0], fa};
                freq_sat <= over_p | over_n;
            end
            // F3
            if (v2) ph_hi <= ph_hi + th_r + {6'd0, pc_r};
        end
    end
endmodule
