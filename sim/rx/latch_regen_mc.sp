* Physical-resistor Monte Carlo variant of latch_regen (issue #349): the same stimuli and
* cards, with the three cells' ideal resistors replaced by the drawn PDK devices under
* the cornerRES.lib res_<idx>_mismatch sections. Simulated, never measured.
* Latch + clock-buffer sizing bench (issue #22). Sizing evidence, not a spec result.
* Ideal 5 GHz clock source (the SG13G2 clock candidates do not meet R20, see
* spec/clock-requirement.md): common mode 0.8333 vdd, +-150 mV per phase, ideal
* quadrature and 50 % duty. Data: +-10 mV differential toggling every 200 ps
* inside the hold phase. A quiescent code-7 CTLE supplies the corner-specific common mode.
.subckt ctle inp inn vcm vdd vss c0 c0b c1 c1b c2 c2b outp outn
*.iopin inp
*.iopin inn
*.iopin vcm
*.iopin vdd
*.iopin vss
*.iopin c0
*.iopin c0b
*.iopin c1
*.iopin c1b
*.iopin c2
*.iopin c2b
*.iopin outp
*.iopin outn
XQ1 outn inp e1 vss npn13G2 Nx=2
XQ2 outp inn e2 vss npn13G2 Nx=2
XRt1a e1 vss vss rppd l=0.585u w=1.0u b=0 m=1
XRt1b e2 vss vss rppd l=0.585u w=1.0u b=0 m=1
XRLa vdd outn vss rsil l=3.12u w=0.5u b=0 m=1
XRLb vdd outp vss rsil l=3.12u w=0.5u b=0 m=1
XCca inp hpp cap_cmim w=10u l=10u m=1
XCcb inn hpn cap_cmim w=10u l=10u m=1
XRca hpp vcm vss rppd l=7.51u w=1.0u b=0 m=1
XRcb hpn vcm vss rppd l=7.51u w=1.0u b=0 m=1
XQfa outn hpp efa vss npn13G2 Nx=7
XQfb outp hpn efb vss npn13G2 Nx=7
XRfa efa vss vss rsil l=3.33u w=0.5u b=0 m=1
XRfb efb vss vss rsil l=3.33u w=0.5u b=0 m=1
XQa0 ca0 hpp ea0 vss npn13G2 Nx=1
XQb0 cb0 hpn eb0 vss npn13G2 Nx=1
XRa0 ea0 vss vss rppd l=1.44u w=1.0u b=0 m=1
XRb0 eb0 vss vss rppd l=1.44u w=1.0u b=0 m=1
XSpa0 outn c0 ca0 vss npn13G2 Nx=1
XSna0 outp c0b ca0 vss npn13G2 Nx=1
XSpb0 outp c0 cb0 vss npn13G2 Nx=1
XSnb0 outn c0b cb0 vss npn13G2 Nx=1
XQa1 ca1 hpp ea1 vss npn13G2 Nx=2
XQb1 cb1 hpn eb1 vss npn13G2 Nx=2
XRa1 ea1 vss vss rppd l=0.585u w=1.0u b=0 m=1
XRb1 eb1 vss vss rppd l=0.585u w=1.0u b=0 m=1
XSpa1 outn c1 ca1 vss npn13G2 Nx=2
XSna1 outp c1b ca1 vss npn13G2 Nx=2
XSpb1 outp c1 cb1 vss npn13G2 Nx=2
XSnb1 outn c1b cb1 vss npn13G2 Nx=2
XQa2 ca2 hpp ea2 vss npn13G2 Nx=4
XQb2 cb2 hpn eb2 vss npn13G2 Nx=4
XRa2 ea2 vss vss rsil l=6.835u w=0.5u b=0 m=1
XRb2 eb2 vss vss rsil l=6.835u w=0.5u b=0 m=1
XSpa2 outn c2 ca2 vss npn13G2 Nx=4
XSna2 outp c2b ca2 vss npn13G2 Nx=4
XSpb2 outp c2 cb2 vss npn13G2 Nx=4
XSnb2 outn c2b cb2 vss npn13G2 Nx=4
.ends
.subckt latch_cml dp dn clkp clkn vdd vss qp qn
*.iopin dp
*.iopin dn
*.iopin clkp
*.iopin clkn
*.iopin vdd
*.iopin vss
*.iopin qp
*.iopin qn
XQs1 qn dp es vss npn13G2 Nx=2
XQs2 qp dn es vss npn13G2 Nx=2
XQh1 qn qp eh vss npn13G2 Nx=2
XQh2 qp qn eh vss npn13G2 Nx=2
XQts es clkp ets vss npn13G2 Nx=2
XQth eh clkn eth vss npn13G2 Nx=2
XRts ets vss vss rsil l=1.635u w=0.5u b=0 m=1
XRth eth vss vss rsil l=1.635u w=0.5u b=0 m=1
XRsl vdd vl vss rsil l=5.72u w=0.5u b=0 m=1
XRLp vl qp vss rsil l=12.035u w=0.5u b=0 m=1
XRLn vl qn vss rsil l=12.035u w=0.5u b=0 m=1
.ends
.subckt clk_buf_quad ck0 ck180 ck90 ck270 vdd vss b0 b180 b90 b270
*.iopin ck0
*.iopin ck180
*.iopin ck90
*.iopin ck270
*.iopin vdd
*.iopin vss
*.iopin b0
*.iopin b180
*.iopin b90
*.iopin b270
XQi1a min ck0 ti1 vss npn13G2 Nx=2
XQi1b mip ck180 ti1 vss npn13G2 Nx=2
XRti1 ti1 vss vss rsil l=4.975u w=0.5u b=0 m=1
XRsi1 vdd vi1 vss rsil l=0.865u w=3.0u b=0 m=1
XRLi1a vi1 min vss rsil l=6.09u w=0.5u b=0 m=1
XRLi1b vi1 mip vss rsil l=6.09u w=0.5u b=0 m=1
XQi2a b180 min ti2 vss npn13G2 Nx=2
XQi2b b0 mip ti2 vss npn13G2 Nx=2
XRti2 ti2 vss vss rsil l=4.975u w=0.5u b=0 m=1
XRsi2 vdd vi2 vss rsil l=0.865u w=3.0u b=0 m=1
XRLi2a vi2 b180 vss rppd l=0.605u w=1.0u b=0 m=1
XRLi2b vi2 b0 vss rppd l=0.605u w=1.0u b=0 m=1
XQq1a mqn ck90 tq1 vss npn13G2 Nx=2
XQq1b mqp ck270 tq1 vss npn13G2 Nx=2
XRtq1 tq1 vss vss rsil l=4.975u w=0.5u b=0 m=1
XRsq1 vdd vq1 vss rsil l=0.865u w=3.0u b=0 m=1
XRLq1a vq1 mqn vss rsil l=6.09u w=0.5u b=0 m=1
XRLq1b vq1 mqp vss rsil l=6.09u w=0.5u b=0 m=1
XQq2a b270 mqn tq2 vss npn13G2 Nx=2
XQq2b b90 mqp tq2 vss npn13G2 Nx=2
XRtq2 tq2 vss vss rsil l=4.975u w=0.5u b=0 m=1
XRsq2 vdd vq2 vss rsil l=0.865u w=3.0u b=0 m=1
XRLq2a vq2 b270 vss rppd l=0.605u w=1.0u b=0 m=1
XRLq2b vq2 b90 vss rppd l=0.605u w=1.0u b=0 m=1
.ends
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
