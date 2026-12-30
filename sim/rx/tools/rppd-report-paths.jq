# Keep the executable names and model identities when archiving a klt report.
(.environment.ngspice_binary, .environment.client_ngspice_binary,
 .environment.remote.worker_environment.simulator.selected_path
 | strings | select(startswith("/"))) |= split("/")[-1]
| (.environment.remote.worker_environment.pdk.root
   | strings | select(startswith("/"))) |= "$PDK_ROOT"
