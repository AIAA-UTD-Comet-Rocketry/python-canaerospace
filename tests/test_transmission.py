import unittest

from src.canaerospace import CANAeroFrame, DataType
from src.canaerospace.transmission import TTSchedule, TTEntry, TTScheduler
from src.canaerospace.transmission_slots import build_entries_for_builder


class TestTransmission(unittest.TestCase):

    def setUp(self):
        self.sent = []
        self.time = {'now': 0.0}

    def tick_up(self, delta=0.01):
        self.time['now'] += delta

    def tick_up_and_poll(self, scheduler, delta=0.01):
        self.tick_up(delta)
        scheduler.poll()

    def count_sent_by_can_id(self, can_id) -> int:
        return [f.can_id for f in self.sent].count(can_id)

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

        entries = build_entries_for_builder(frame_builder)
        schedule = TTSchedule()
        schedule.register(entries[0])
        schedule.register(entries[9])
        schedule.register(entries[10])
        sched = TTScheduler(schedule=schedule, send=send, now=now)
        self.tick_up_and_poll(sched, delta=0.00)
        self.assertEqual(len(self.sent), 3)

        # A simple send from t=0 should send all messages, even tho their intervals are different
        self.assertEqual(self.count_sent_by_can_id(entries[0].slot.can_id), 1)
        self.assertEqual(self.count_sent_by_can_id(entries[9].slot.can_id), 1)
        self.assertEqual(self.count_sent_by_can_id(entries[10].slot.can_id), 1)

        # CAN_ID=300 has an interval of 0.0125 while CAN_ID=314,316 have intervals of 0.1
        # So ticking up 0.0125 should trigger CAN_ID=300 to re-send but CAN_ID=314, 316 should not re-send (half interval to go)
        self.tick_up_and_poll(sched, delta=0.0125)
        self.assertEqual(self.count_sent_by_can_id(entries[0].slot.can_id), 2)
        self.assertEqual(self.count_sent_by_can_id(entries[9].slot.can_id), 1)
        self.assertEqual(self.count_sent_by_can_id(entries[10].slot.can_id), 1)
        # Now ticking up 0.09 brings us over 0.1, which should indeed trigger all 3 messages again
        self.tick_up_and_poll(sched, delta=0.09)
        self.assertEqual(self.count_sent_by_can_id(entries[0].slot.can_id), 3)
        self.assertEqual(self.count_sent_by_can_id(entries[9].slot.can_id), 2)
        self.assertEqual(self.count_sent_by_can_id(entries[10].slot.can_id), 2)

    def test_scheduler_rejects_double_registration(self):
        entries = build_entries_for_builder(lambda _: None)
        sch = TTSchedule()
        sch.register(entries[0])
        with self.assertRaises(ValueError):
            sch.register(entries[0])


if __name__ == '__main__':
    unittest.main()
