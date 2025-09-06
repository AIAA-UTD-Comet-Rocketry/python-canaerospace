class FakeTransmitter:
    def __init__(self):
        self.frames = []

    def __call__(self, frame):
        self.frames.append(frame)
