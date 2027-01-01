from types import SimpleNamespace as NS
import fakegpu as g

B = g.BOARD
NVML_CLOCK_SM = NVML_CLOCK_MEM = NVML_TEMPERATURE_GPU = 0
class NVMLError(Exception): pass
nvmlInit = lambda: None
nvmlDeviceGetHandleByIndex = lambda i: i
nvmlDeviceGetCount = lambda: 1
def nvmlDeviceGetTotalEnergyConsumption(h):
    if B.get("no_counter"):
        raise NVMLError("Not Supported")
    return int(g.joules * 1000)
def nvmlDeviceGetPowerUsage(h):
    g.clock += 1e-4 if g.clock < 102.5 else 0  # the refresh probe polls without sleeping
    return int(B["idle_w"] * 1000)
nvmlDeviceGetName = lambda h: B["name"]
nvmlDeviceGetUUID = lambda h: B["uuid"]
nvmlDeviceGetPciInfo = lambda h: NS(busId="0")
nvmlSystemGetDriverVersion = lambda: "fake"
nvmlSystemGetCudaDriverVersion = lambda: 12040
nvmlDeviceGetMemoryInfo = lambda h: NS(total=1)
nvmlDeviceGetPowerManagementLimit = nvmlDeviceGetEnforcedPowerLimit = nvmlDeviceGetPowerManagementDefaultLimit = lambda h: B["limit_w"] * 1000
nvmlDeviceGetMaxClockInfo = nvmlDeviceGetClockInfo = lambda h, k: 1
nvmlDeviceGetTemperature = lambda h, k: 40
nvmlDeviceGetPersistenceMode = lambda h: 1
nvmlDeviceGetCurrentClocksEventReasons = lambda h: B.get("reasons", 0)
nvmlDeviceGetComputeRunningProcesses = lambda h: []
nvmlDeviceGetUtilizationRates = lambda h: NS(gpu=B.get("busy", 0))
