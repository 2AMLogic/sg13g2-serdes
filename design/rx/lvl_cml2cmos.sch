v {xschem version=3.4.6 file_version=1.2
* lvl_cml2cmos: an npn13G2 pair steers current between matched collector loads.
* When ip rises above in, cp falls and the thin-oxide inverter drives op high.
* Rsl drops the collector supply below vdd. Sized on the latch-driven 20 fF
* schematic bench (issue #251).
}
G {}
K {}
V {}
S {}
E {}
C {devices/iopin.sym} -120 -200 0 0 {name=p1 lab=ip}
C {devices/iopin.sym} -120 -180 0 0 {name=p2 lab=in}
C {devices/iopin.sym} -120 -160 0 0 {name=p3 lab=vdd}
C {devices/iopin.sym} -120 -140 0 0 {name=p4 lab=vss}
C {devices/iopin.sym} -120 -120 0 0 {name=p5 lab=op}
C {sg13g2_pr/npn13G2.sym} 100 60 0 0 {name=Qp model=npn13G2 spiceprefix=X Nx=1}
C {devices/lab_pin.sym} 120 30 2 0 {name=l1 sig_type=std_logic lab=cp}
C {devices/lab_pin.sym} 80 60 0 0 {name=l2 sig_type=std_logic lab=ip}
C {devices/lab_pin.sym} 120 90 2 0 {name=l3 sig_type=std_logic lab=et}
C {devices/lab_pin.sym} 120 60 2 0 {name=l4 sig_type=std_logic lab=vss}
C {sg13g2_pr/npn13G2.sym} 260 60 0 0 {name=Qn model=npn13G2 spiceprefix=X Nx=1}
C {devices/lab_pin.sym} 280 30 2 0 {name=l5 sig_type=std_logic lab=cn}
C {devices/lab_pin.sym} 240 60 0 0 {name=l6 sig_type=std_logic lab=in}
C {devices/lab_pin.sym} 280 90 2 0 {name=l7 sig_type=std_logic lab=et}
C {devices/lab_pin.sym} 280 60 2 0 {name=l8 sig_type=std_logic lab=vss}
C {devices/res.sym} 420 60 0 0 {name=Rt value=150 m=1}
C {devices/lab_pin.sym} 420 30 0 0 {name=l9 sig_type=std_logic lab=et}
C {devices/lab_pin.sym} 420 90 0 0 {name=l10 sig_type=std_logic lab=vss}
C {devices/res.sym} 100 190 0 0 {name=Rsl value=33 m=1}
C {devices/lab_pin.sym} 100 160 0 0 {name=l11 sig_type=std_logic lab=vdd}
C {devices/lab_pin.sym} 100 220 0 0 {name=l12 sig_type=std_logic lab=cl}
C {devices/res.sym} 260 190 0 0 {name=RLp value=850 m=1}
C {devices/lab_pin.sym} 260 160 0 0 {name=l13 sig_type=std_logic lab=cl}
C {devices/lab_pin.sym} 260 220 0 0 {name=l14 sig_type=std_logic lab=cp}
C {devices/res.sym} 420 190 0 0 {name=RLn value=850 m=1}
C {devices/lab_pin.sym} 420 160 0 0 {name=l15 sig_type=std_logic lab=cl}
C {devices/lab_pin.sym} 420 220 0 0 {name=l16 sig_type=std_logic lab=cn}
C {sg13g2_pr/sg13_lv_pmos.sym} 100 320 0 0 {name=Mpu l=0.13u w=8u ng=1 m=1 model=sg13_lv_pmos spiceprefix=X}
C {devices/lab_pin.sym} 120 350 2 0 {name=l17 sig_type=std_logic lab=op}
C {devices/lab_pin.sym} 80 320 0 0 {name=l18 sig_type=std_logic lab=cp}
C {devices/lab_pin.sym} 120 290 2 0 {name=l19 sig_type=std_logic lab=vdd}
C {devices/lab_pin.sym} 120 320 2 0 {name=l20 sig_type=std_logic lab=vdd}
C {sg13g2_pr/sg13_lv_nmos.sym} 260 320 0 0 {name=Mnd l=0.13u w=5u ng=1 m=1 model=sg13_lv_nmos spiceprefix=X}
C {devices/lab_pin.sym} 280 290 2 0 {name=l21 sig_type=std_logic lab=op}
C {devices/lab_pin.sym} 240 320 0 0 {name=l22 sig_type=std_logic lab=cp}
C {devices/lab_pin.sym} 280 350 2 0 {name=l23 sig_type=std_logic lab=vss}
C {devices/lab_pin.sym} 280 320 2 0 {name=l24 sig_type=std_logic lab=vss}
