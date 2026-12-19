* R9 termination + pad + CTLE (code 0), |Zdiff| at 0.1 and 5 GHz.
* Cpad_p/n use parasitics.nets[].capacitance_ff for padp/n (metal to substrate):
* layout/analog/pads/records/2026-12-11-t024451-9d0c761/extract-rx_term_pad.json
* RX cell without bondpads; ideal resistors, PDK clamp diodes, rail coupling omitted.
.subckt rx_term_pad padp padn vcm vdd vss inp inn
*.iopin padp
*.iopin padn
*.iopin vcm
*.iopin vdd
*.iopin vss
*.iopin inp
*.iopin inn
Rtp padp vcm 50 m=1
Rtn padn vcm 50 m=1
Cpad_p padp vss 26.284768f m=1
Cpad_n padn vss 26.064676f m=1
XDesd_pu vdd padp vss diodevdd_2kv m=1
XDesd_pd vdd padp vss diodevss_2kv m=1
XDesd_nu vdd padn vss diodevdd_2kv m=1
XDesd_nd vdd padn vss diodevss_2kv m=1
Rsp padp inp 4 m=1
Rsn padn inn 4 m=1
.ends
.include ../../design/rx/netlists/ctle.spice
Vdd vdd 0 1.2
Bvcm vcm 0 V=0.7917*v(vdd)
Vip padp vcm dc 0 ac 0.5
Vin padn vcm dc 0 ac -0.5
Xpad padp padn vcm vdd 0 inp inn rx_term_pad
Xc inp inn vcm vdd 0 kl klb kl klb kl klb op on ctle
Bkl kl 0 V=v(vdd)-0.25
Bklb klb 0 V=v(vdd)
Clp op 0 80f
Cln on 0 80f
* The two shunts differ. Sense differential current as (I(Vip)-I(Vin))/2.
Hip iz izn Vip 0.5
Hin izn 0 Vin -0.5
