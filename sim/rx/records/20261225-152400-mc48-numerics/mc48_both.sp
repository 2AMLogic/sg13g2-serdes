* one draw of latch_regen_mc: both
.options seed=2050961585
.param mc_sample_index=48
.param mc_process_seed=1027045914
.param mc_mismatch_seed=808956800
.lib "/home/ubuntu/share/pdk/ihp-sg13g2/libs.tech/ngspice/models/cornerHBT.lib" hbt_bcs
.lib "/home/ubuntu/share/pdk/ihp-sg13g2/libs.tech/ngspice/models/cornerCAP.lib" cap_bcs
.lib "/home/ubuntu/share/pdk/ihp-sg13g2/libs.tech/ngspice/models/cornerDIO.lib" dio_ff
.lib "/home/ubuntu/share/pdk/ihp-sg13g2/libs.tech/ngspice/models/cornerRES.lib" res_bcs_mismatch
.include /home/ubuntu/GitHub/sg13g2-serdes/.loom/worktrees/pr-424/sim/rx/latch_regen_mc.sp
.temp 125
.options reltol=1e-4 vntol=1e-7 abstol=1e-13 chgtol=1e-16
.meas tran latch_t_regen_up trig v(ck) val=0 fall=1 td=2.35n targ v(q) val=0.25 rise=1 td=2.35n to=2.75n
.meas tran latch_t_regen_dn trig v(ck) val=0 fall=1 td=2.55n targ v(q) val=-0.25 fall=1 td=2.55n to=2.95n
.meas tran latch_t_regen_up_lo trig v(ck) val=0 fall=1 td=2.35n targ v(q) val=0.1 rise=1 td=2.35n to=2.75n
.meas tran latch_t_regen_dn_lo trig v(ck) val=0 fall=1 td=2.55n targ v(q) val=-0.1 fall=1 td=2.55n to=2.95n
.meas tran latch_input_cm_v find v(dcm) at=2n
.meas tran latch_output_cm_v avg v(qcm) from=2n to=3n
.meas tran latch_q_max_v max v(q) from=2n to=3n
.meas tran latch_q_min_v min v(q) from=2n to=3n
.meas tran latch_xl_qs1_vc_max max v(qn)
.meas tran latch_xl_qs2_vc_max max v(qp)
.meas tran latch_xl_qh1_vc_max max v(qn)
.meas tran latch_xl_qh2_vc_max max v(qp)
.meas tran latch_xl_qts_vc_max max v(xl.es)
.meas tran latch_xl_qth_vc_max max v(xl.eh)
.control
pre_osdi /home/ubuntu/share/pdk/ihp-sg13g2/libs.tech/ngspice/osdi/r3_cmc.osdi
alter Vdd = 1.32
tran 2p 3n 0 0.025p
.endc
.end
