* R9 RX return loss bench (issue #243, evidence gate G4): SDD11 of the termination +
* extracted pad + CTLE (code 0) from a 100 ohm differential port. A BENCH, not a
* result: the record under sim/rx/records/ grades it. Simulated, never measured.
* Two copies of the pad_ac network. Port copy: SDD11 = 2*(v(padp)-v(padn))/Vs - 1 for
* Vs = 1 V differential (node s). Z copy: a 1 A differential AC current drives the pad,
* so its differential voltage in volts is |Zdiff| in ohms (node vdiffz).
* Cpad_p/n use parasitics.nets[].capacitance_ff for padp/n (metal to substrate):
* layout/analog/pads/records/2026-12-11-t024451-9d0c761/extract-rx_term_pad.json
* RX cell without bondpads; PDK clamp diodes, rail coupling omitted.
* Resistors are ideal and scaled together by the corners.params row r9_rscale (0.9, 1.0, 1.1):
* one sheet resistance, so one resistor corner moves all four.
.param r9_rscale=1
.subckt rx_term_pad padp padn vcm vdd vss inp inn
*.iopin padp
*.iopin padn
*.iopin vcm
*.iopin vdd
*.iopin vss
*.iopin inp
*.iopin inn
Rtp padp vcm '50*r9_rscale' m=1
Rtn padn vcm '50*r9_rscale' m=1
Cpad_p padp vss 26.284768f m=1
Cpad_n padn vss 26.064676f m=1
XDesd_pu vdd padp vss diodevdd_2kv m=1
XDesd_pd vdd padp vss diodevss_2kv m=1
XDesd_nu vdd padn vss diodevdd_2kv m=1
XDesd_nd vdd padn vss diodevss_2kv m=1
Rsp padp inp '4*r9_rscale' m=1
Rsn padn inn '4*r9_rscale' m=1
.ends
.include ../../design/rx/netlists/ctle.spice
Vdd vdd 0 1.2
Bvcm vcm 0 V=0.7917*v(vdd)
Bkl kl 0 V=v(vdd)-0.25
Bklb klb 0 V=v(vdd)
Xpad padp padn vcm vdd 0 inp inn rx_term_pad
Xc inp inn vcm vdd 0 kl klb kl klb kl klb op on ctle
Clp op 0 80f
Cln on 0 80f
* 100 ohm differential AC port: 2 x 50 ohm. The coupling capacitors keep the DC point;
* at 1 MHz they are 0.32 mohm in total, and leave -116 dB of SDD11 on a 100 ohm load.
Vportp portp 0 dc 0 ac 0.5
Vportn portn 0 dc 0 ac -0.5
Rportp portp portcp 50
Rportn portn portcn 50
Cportp portcp padp 1m
Cportn portcn padn 1m
* SDD11 = 2*v(pad diff)/Vs - 1  (Vs = 1 V differential)
Ed a 0 vol='2*(v(padp)-v(padn))'
Vm s a dc 0 ac -1
Xzpad zpadp zpadn vcm vdd 0 zinp zinn rx_term_pad
Xzc zinp zinn vcm vdd 0 kl klb kl klb kl klb zop zon ctle
Clpz zop 0 80f
Clnz zon 0 80f
* 1 A differential AC current into the Z copy: vm(vdiffz) = |Zdiff| in ohm
Iip 0 zpadp dc 0 ac 1
Iin zpadn 0 dc 0 ac 1
Evdiffz vdiffz 0 zpadp zpadn 1
