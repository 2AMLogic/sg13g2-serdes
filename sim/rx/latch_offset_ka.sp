* Latch input-offset bench (issue #457). Sizing evidence, not a spec result.
* latch_cml.spice sha256 1d0996da4c387373e1c9137ed3e46752df900dc9a7eb03498f0e7b38ccadc30c
* Clock buffer and common mode as latch_regen.sp: ideal 5 GHz clock source,
* common mode 0.8333 vdd, +-150 mV per phase, ideal quadrature and 50 % duty;
* a quiescent code-7 CTLE supplies the corner-specific data common mode.
* Both cells are at nominal devices: their HBTs sit behind npn13G2_nom, which
* sets the PDK's mm_ok=0, so under an HBT _mismatch section only the six
* latch HBTs and its five rsil resistors draw.
* Each search starts a fresh transient on this die from zero differential drive.
* Apply opposite writes over the same 0-270 ps window, then probe at 495 ps.
* Vd2 starts outside the search bracket. Altering it selects the second prior
* state and its own test voltage, independent of the last Vd probe.
.subckt npn13G2_nom c b e bn params: Nx=1
Xq c b e bn npn13G2 Nx={Nx} mm_ok=0
.ends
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
XQ1 outn inp e1 vss npn13G2_nom Nx=2
XQ2 outp inn e2 vss npn13G2_nom Nx=2
Rt1a e1 vss 220 m=1
Rt1b e2 vss 220 m=1
RLa vdd outn 60 m=1
RLb vdd outp 60 m=1
XCca inp hpp cap_cmim w=10u l=10u m=1
XCcb inn hpn cap_cmim w=10u l=10u m=1
Rca hpp vcm 2000 m=1
Rcb hpn vcm 2000 m=1
XQfa outn hpp efa vss npn13G2_nom Nx=7
XQfb outp hpn efb vss npn13G2_nom Nx=7
Rfa efa vss 62.86 m=1
Rfb efb vss 62.86 m=1
XQa0 ca0 hpp ea0 vss npn13G2_nom Nx=1
XQb0 cb0 hpn eb0 vss npn13G2_nom Nx=1
Ra0 ea0 vss 440 m=1
Rb0 eb0 vss 440 m=1
XSpa0 outn c0 ca0 vss npn13G2_nom Nx=1
XSna0 outp c0b ca0 vss npn13G2_nom Nx=1
XSpb0 outp c0 cb0 vss npn13G2_nom Nx=1
XSnb0 outn c0b cb0 vss npn13G2_nom Nx=1
XQa1 ca1 hpp ea1 vss npn13G2_nom Nx=2
XQb1 cb1 hpn eb1 vss npn13G2_nom Nx=2
Ra1 ea1 vss 220 m=1
Rb1 eb1 vss 220 m=1
XSpa1 outn c1 ca1 vss npn13G2_nom Nx=2
XSna1 outp c1b ca1 vss npn13G2_nom Nx=2
XSpb1 outp c1 cb1 vss npn13G2_nom Nx=2
XSnb1 outn c1b cb1 vss npn13G2_nom Nx=2
XQa2 ca2 hpp ea2 vss npn13G2_nom Nx=4
XQb2 cb2 hpn eb2 vss npn13G2_nom Nx=4
Ra2 ea2 vss 110 m=1
Rb2 eb2 vss 110 m=1
XSpa2 outn c2 ca2 vss npn13G2_nom Nx=4
XSna2 outp c2b ca2 vss npn13G2_nom Nx=4
XSpb2 outp c2 cb2 vss npn13G2_nom Nx=4
XSnb2 outn c2b cb2 vss npn13G2_nom Nx=4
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
XQi1a min ck0 ti1 vss npn13G2_nom Nx=2
XQi1b mip ck180 ti1 vss npn13G2_nom Nx=2
Rti1 ti1 vss 85 m=1
Rsi1 vdd vi1 5 m=1
RLi1a vi1 min 100 m=1
RLi1b vi1 mip 100 m=1
XQi2a b180 min ti2 vss npn13G2_nom Nx=2
XQi2b b0 mip ti2 vss npn13G2_nom Nx=2
Rti2 ti2 vss 85 m=1
Rsi2 vdd vi2 5 m=1
RLi2a vi2 b180 225 m=1
RLi2b vi2 b0 225 m=1
XQq1a mqn ck90 tq1 vss npn13G2_nom Nx=2
XQq1b mqp ck270 tq1 vss npn13G2_nom Nx=2
Rtq1 tq1 vss 85 m=1
Rsq1 vdd vq1 5 m=1
RLq1a vq1 mqn 100 m=1
RLq1b vq1 mqp 100 m=1
XQq2a b270 mqn tq2 vss npn13G2_nom Nx=2
XQq2b b90 mqp tq2 vss npn13G2_nom Nx=2
Rtq2 tq2 vss 85 m=1
Rsq2 vdd vq2 5 m=1
RLq2a vq2 b270 225 m=1
RLq2b vq2 b90 225 m=1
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
Vwrite wr 0 PWL(0 0 0.02n 0.3 0.25n 0.3 0.27n 0)
Vprobe probe 0 PWL(0 0 0.25n 0 0.27n 1)
Vd first 0 -0.005
Vd2 second 0 1
Bctl ctl 0 V=(v(second)>0.5) ? v(first) : v(second)
Bset setl 0 V=v(wr)*((v(second)>0.5) ? -1 : 1)
Vos os 0 0.005
Bdp dp dcm V=0.5*(v(setl)+v(probe)*(v(ctl)+v(os)))
Bdn dn dcm V=-0.5*(v(setl)+v(probe)*(v(ctl)+v(os)))
Xl dp dn b0 b180 vdd 0 qp qn latch_cml
Bq q 0 V=v(qp)-v(qn)
Bqcm qcm 0 V=(v(qp)+v(qn))/2
Bckcm ckcm 0 V=(v(b0)+v(b180))/2
Bdin din 0 V=v(dp)-v(dn)
