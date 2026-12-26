* HBT mismatch independence probe (issue #457): four npn13G2 Nx=2 at one bias, each
* with its own base and collector source, so the ratio of any two collector currents
* moves from draw to draw only if every instance draws its own area factor.
* Simulated, never measured.
Vb1 b1 0 0.78
Vc1 c1 0 1.0
XQ1 c1 b1 0 vss npn13G2 Nx=2
Vb2 b2 0 0.78
Vc2 c2 0 1.0
XQ2 c2 b2 0 vss npn13G2 Nx=2
Vb3 b3 0 0.78
Vc3 c3 0 1.0
XQ3 c3 b3 0 vss npn13G2 Nx=2
Vb4 b4 0 0.78
Vc4 c4 0 1.0
XQ4 c4 b4 0 vss npn13G2 Nx=2
Vdmy dmy 0 0
