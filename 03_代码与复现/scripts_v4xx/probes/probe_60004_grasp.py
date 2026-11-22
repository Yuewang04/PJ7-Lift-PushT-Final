import handover_v18 as h

print("--- Testing DELIVER_OFF=0.0 on Seed 60004 ---")
h.DELIVER_OFF = 0.0
r = h.test_handover(60004, verbose=True)
print("Result with DELIVER_OFF=0.0:", r["success"], "arm1_handle:", r["arm1_handle"], "h_rel:", r["h_rel"], "g1:", r["g1"])
