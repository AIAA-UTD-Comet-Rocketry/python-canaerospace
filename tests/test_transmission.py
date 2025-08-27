import unittest

from src.canaerospace import CANAeroFrame, DataType
from src.canaerospace.transmission import TTSchedule


class TestTransmission(unittest.TestCase):

    def setUp(self):
        self.sent = []
        self.time = {'now': 0.0}

    def test_three_slots(self):
        def send(f): self.sent.append(f)

        def now(): return self.time['now']

        def frame_builder(can_id, **kwargs):
            return lambda: CANAeroFrame.build(
                can_id=can_id,
                node_id=0x01,
                data_type=DataType.FLOAT,
                service_code=0x01,
                message_code=0x01,
                values=kwargs.get('values', (1.0,))
            )

        def slot_builder(slot, interval, frame):
            pass

        schedule = TTSchedule()
        schedule.register()
