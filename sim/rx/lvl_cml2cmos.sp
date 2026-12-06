* lvl_cml2cmos sizing bench, driven by the latch it loads in rx_top (issue #241,
* evidence gate G3). SIZING EVIDENCE, not a spec result.
* Half-rate sizing stimulus: dp/dn alternate every 200 ps (5 Gb/s, +-20 mV
* differential). Transitions occur during hold, before the d0 sample aperture.
* In rx_top the transparent latch sees the 10 Gb/s CTLE output (100 ps UI).
* At lock, d0/d180 close at eye centres; an alternating input gives about 50 ps
* from crossing to decision. Only the favourable b0/b180 path is simulated.
* On transitions the e90/e270 Alexander samplers close near zero differential:
* settled d0 drive is an optimistic bound on swing and settling margin for them.
* Load on d0: 20f to ground (assumption: the CMOS deserializer behind it does not
* exist yet). The converter supply goes through the 0 V source Vddc so its current
* is read alone. Threshold nodes: vdd/2 (on), 90 % (n90) and 10 % (n10) of vdd.
* Latch + clock-buffer sizing bench (issue #22). Sizing evidence, not a spec result.
* Ideal 5 GHz clock source (the SG13G2 clock candidates do not meet R20, see
* spec/clock-requirement.md): common mode 0.8333 vdd, +-150 mV per phase, ideal
* quadrature and 50 % duty. Opposite data legs swing +-10 mV about 0.8167 vdd
* (the CTLE output common mode): +-20 mV differential, 40 mV peak to peak.
* Transitions start every 200 ps inside the hold phase; the period is 400 ps.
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
Bdcm dcm 0 V=0.8167*v(vdd)
Vdp dp dcm pulse(-0.01 0.01 250p 20p 20p 180p 400p)
Vdn dn dcm pulse(0.01 -0.01 250p 20p 20p 180p 400p)
Xl dp dn b0 b180 vdd 0 qp qn latch_cml
Bck ck 0 V=v(b0)-v(b180)
Bq q 0 V=v(qp)-v(qn)
.include ../../design/rx/netlists/lvl_cml2cmos.spice
Vddc vdd cdd dc 0
Xlvl qp qn cdd 0 d0 lvl_cml2cmos
Cd0 d0 0 20f
Bon on 0 V=v(d0)-0.5*v(vdd)
Bn90 n90 0 V=v(d0)-0.9*v(vdd)
Bn10 n10 0 V=v(d0)-0.1*v(vdd)
