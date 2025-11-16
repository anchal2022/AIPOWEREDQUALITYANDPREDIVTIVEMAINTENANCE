import pandas as pd

df = pd.read_csv("ai4i2020.csv")

df = df.rename(columns={
    "Air temperature [K]": "ambient_temp",
    "Process temperature [K]": "reflow_temp",
    "Rotational speed [rpm]": "conveyor_speed",
    "Torque [Nm]": "motor_load",
    "Tool wear [min]": "nozzle_wear",
    "Machine failure": "pcb_machine_failure",
    "Type": "line_type"
})

# optional: PCB machine id add
df["machine_id"] = "Reflow_Line_1"

df.to_csv("pcb_maintenance_dataset.csv", index=False)
