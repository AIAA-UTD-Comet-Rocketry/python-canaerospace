from src.canaerospace import CANASMessage


class FakeTransmitter:
    def __init__(self) -> None:
        self.frames: list[CANASMessage] = []

    def __call__(self, frame: CANASMessage) -> None:
        self.frames.append(frame)
