* Latch + clock-buffer sizing bench (issue #22). Sizing evidence, not a spec result.
* Ideal 5 GHz clock source (the SG13G2 clock candidates do not meet R20, see
* spec/clock-requirement.md): common mode 0.8333 vdd, +-150 mV per phase, ideal
* quadrature and 50 % duty. Data: +-10 mV differential toggling every 200 ps
* inside the hold phase. A quiescent code-7 CTLE supplies the corner-specific common mode.
.include ../../design/rx/netlists/ctle.spice
.include ../../design/rx/netlists/latch_cml.spice
.include ../../design/rx/netlists/clk_buf_quad.spice
Vdd vdd 0 1.2
Bck0 ck0 0 V=0.8333*v(vdd)+0.15*sin(2*3.14159265*5e9*time+0*3.14159265/180)
Bck180 ck180 0 V=0.8333*v(vdd)+0.15*sin(2*3.14159265*5e9*time+180*3.14159265/180)
Bck90 ck90 0 V=0.8333*v(vdd)+0.15*sin(2*3.14159265*5e9*time+90*3.14159265/180)
Bck270 ck270 0 V=0.8333*v(vdd)+0.15*sin(2*3.14159265*5e9*time+270*3.14159265/180)
Xclk ck0 ck180 ck90 ck270 vdd 0 b0 b180 b90 b270 clk_buf_quad
Cb0 b0 0 20f
Cb1 b180 0 20f
Cb2 b90 0 20f
Cb3 b270 0 20f
Bin_cm in_cm 0 V=0.7917*v(vdd)
Bkl kl 0 V=v(vdd)-0.25
Xref in_cm in_cm in_cm vdd 0 vdd kl vdd kl vdd kl op on ctle
Bdcm dcm 0 V=(v(op)+v(on))/2
Vdp dp dcm pulse(-0.01 0.01 250p 20p 20p 180p 400p)
Vdn dn dcm pulse(0.01 -0.01 250p 20p 20p 180p 400p)
Xl dp dn b0 b180 vdd 0 qp qn latch_cml
Bck ck 0 V=v(b0)-v(b180)
Bqcm qcm 0 V=(v(qp)+v(qn))/2
Bq q 0 V=v(qp)-v(qn)
Bclk_xclk_qi1a_vbe_node clk_xclk_qi1a_vbe_node 0 V=v(xclk.ti1)-v(ck0)
Bclk_xclk_qi1a_vce_node clk_xclk_qi1a_vce_node 0 V=v(xclk.min)-v(xclk.ti1)
Bclk_xclk_qi1b_vbe_node clk_xclk_qi1b_vbe_node 0 V=v(xclk.ti1)-v(ck180)
Bclk_xclk_qi1b_vce_node clk_xclk_qi1b_vce_node 0 V=v(xclk.mip)-v(xclk.ti1)
Bclk_xclk_qi2a_vbe_node clk_xclk_qi2a_vbe_node 0 V=v(xclk.ti2)-v(xclk.min)
Bclk_xclk_qi2a_vce_node clk_xclk_qi2a_vce_node 0 V=v(b180)-v(xclk.ti2)
Bclk_xclk_qi2b_vbe_node clk_xclk_qi2b_vbe_node 0 V=v(xclk.ti2)-v(xclk.mip)
Bclk_xclk_qi2b_vce_node clk_xclk_qi2b_vce_node 0 V=v(b0)-v(xclk.ti2)
Bclk_xclk_qq1a_vbe_node clk_xclk_qq1a_vbe_node 0 V=v(xclk.tq1)-v(ck90)
Bclk_xclk_qq1a_vce_node clk_xclk_qq1a_vce_node 0 V=v(xclk.mqn)-v(xclk.tq1)
Bclk_xclk_qq1b_vbe_node clk_xclk_qq1b_vbe_node 0 V=v(xclk.tq1)-v(ck270)
Bclk_xclk_qq1b_vce_node clk_xclk_qq1b_vce_node 0 V=v(xclk.mqp)-v(xclk.tq1)
Bclk_xclk_qq2a_vbe_node clk_xclk_qq2a_vbe_node 0 V=v(xclk.tq2)-v(xclk.mqn)
Bclk_xclk_qq2a_vce_node clk_xclk_qq2a_vce_node 0 V=v(b270)-v(xclk.tq2)
Bclk_xclk_qq2b_vbe_node clk_xclk_qq2b_vbe_node 0 V=v(xclk.tq2)-v(xclk.mqp)
Bclk_xclk_qq2b_vce_node clk_xclk_qq2b_vce_node 0 V=v(b90)-v(xclk.tq2)
Blatch_xl_qs1_vbe_node latch_xl_qs1_vbe_node 0 V=v(xl.es)-v(dp)
Blatch_xl_qs1_vce_node latch_xl_qs1_vce_node 0 V=v(qn)-v(xl.es)
Blatch_xl_qs2_vbe_node latch_xl_qs2_vbe_node 0 V=v(xl.es)-v(dn)
Blatch_xl_qs2_vce_node latch_xl_qs2_vce_node 0 V=v(qp)-v(xl.es)
Blatch_xl_qh1_vbe_node latch_xl_qh1_vbe_node 0 V=v(xl.eh)-v(qp)
Blatch_xl_qh1_vce_node latch_xl_qh1_vce_node 0 V=v(qn)-v(xl.eh)
Blatch_xl_qh2_vbe_node latch_xl_qh2_vbe_node 0 V=v(xl.eh)-v(qn)
Blatch_xl_qh2_vce_node latch_xl_qh2_vce_node 0 V=v(qp)-v(xl.eh)
Blatch_xl_qts_vbe_node latch_xl_qts_vbe_node 0 V=v(xl.ets)-v(b0)
Blatch_xl_qts_vce_node latch_xl_qts_vce_node 0 V=v(xl.es)-v(xl.ets)
Blatch_xl_qth_vbe_node latch_xl_qth_vbe_node 0 V=v(xl.eth)-v(b180)
Blatch_xl_qth_vce_node latch_xl_qth_vce_node 0 V=v(xl.eh)-v(xl.eth)
