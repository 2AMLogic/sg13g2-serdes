* RX termination rppd corner bench (issue #240, R9 gate G1): the two ideal
* 50 ohm legs of design/rx/rx_term_pad are replaced by PDK rppd instances
* w=2u, l=0.5015u, m=2 parallel strips, two contacts per strip.
* Pinned model: R_side = (2*rz + rsh*l/(w + 0.012 um))/m, rz = 35 ohm*um/w.
* At rsh = 260, first-order nominal is 49.903 ohm per side, 99.806 differential.
* As in pad_ac: PLACEHOLDER pad capacitance, ideal 4 ohm series elements,
* ideal CTLE-internal resistors, code-0 CTLE hanging on the pad.
* Candidate termination: the assembled pad draws all four resistors in rsil.
* l=0.5015u is simulation-only (off the 0.005 um drawing grid).
* NOT a return-loss result: R9 SDD11 is graded on extracted layout (#24/#28).
* Tolerance figures trace to spec/sources/rppd-tolerance-window.md (PDK
* process spec Rev. 1.2 p.11 vs cornerRES.lib; discrepancy reported, not
* reconciled). Sizing evidence from a simulation, never a measurement.
* p.11 window member: the corners.params axis p11x (0 = low-sheet/wide edge,
* 1 = high-sheet/narrow edge) selects the strip width, and from it BOTH the
* body (rsh_rppd, width-delta folded as in the source note) and the contact
* term (rzspec, RCRPPD in ohm*um of width) -- the deck-level params below.
* Both terms scale by 2.006/p11w, relative to the p.11 width target, so the
* target edge (260 ohm/sq, 2.006 um) reproduces the model nominal (issue #345).
.include ../../design/rx/netlists/ctle.spice
.param p11x = 0
.param p11w = 2.036-0.06*p11x
.param p11sheet = 235+50*p11x
.param rsh_rppd = p11sheet*2.006/p11w
.param p11rzspec = 35e-6*2.006/p11w
Vleg padp rtp_sense 0
Hleg ileg 0 Vleg 1
XRtp rtp_sense vcm 0 rppd w=2u l=0.5015u m=2 b=0 rzspec=p11rzspec
XRtn padn vcm 0 rppd w=2u l=0.5015u m=2 b=0 rzspec=p11rzspec
Cpad_p padp 0 50f m=1
Cpad_n padn 0 50f m=1
XDesd_pu vdd padp 0 diodevdd_2kv m=1
XDesd_pd vdd padp 0 diodevss_2kv m=1
XDesd_nu vdd padn 0 diodevdd_2kv m=1
XDesd_nd vdd padn 0 diodevss_2kv m=1
Rsp padp inp 4 m=1
Rsn padn inn 4 m=1
Vdd vdd 0 1.2
Bvcm vcm 0 V=0.7917*v(vdd)
Vip padp vcm dc 0 ac 0.5
Vin padn vcm dc 0 ac -0.5
Xc inp inn vcm vdd 0 kl klb kl klb kl klb op on ctle
Bkl kl 0 V=v(vdd)-0.25
Bklb klb 0 V=v(vdd)
Clp op 0 80f
Cln on 0 80f
Hip iz 0 Vip 1
* Differential probe: Hin senses I(Vin) with the same orientation as Hip;
* Eid forms (iz - izn)/2 on the complex phasors, so vm(idf) = |I_diff|.
Hin izn 0 Vin 1
Eid idf 0 iz izn 0.5
