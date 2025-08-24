from src.canaerospace import ECU
from src.canaerospace.directory import default_directory


class FakeTransmitter:
    def __init__(self):
        self.frames = []

    def __call__(self, frame):
        self.frames.append(frame)

def test_ecu_transmitter():
    transmitter = FakeTransmitter()
    ecu = ECU(
        node_id=4,
        directory=default_directory(),
        transmitter=transmitter
    )
    assert len(transmitter.frames) == 0
    ecu.register("pitch")
    ecu.set("pitch", 0.69)
    assert len(transmitter.frames) == 1
    assert transmitter.frames[0]["pitch"] == 0.69