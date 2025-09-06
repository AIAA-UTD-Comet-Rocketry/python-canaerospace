import unittest

from src.canaerospace import CANAeroFrame
from src.canaerospace.enums import ServiceCode, DataType
from src.canaerospace.services import NodeServiceHandler


class Recorder:

    def __init(self):
        self._last = None

    def __call__(self, last):
        self._last = last

    @property
    def last(self) -> CANAeroFrame:
        return self._last


class TestService(unittest.TestCase):

    def setUp(self):
        self.fake_recorder = Recorder()
        self.node_service_handler = NodeServiceHandler(
            self.fake_recorder, node_id=0x01)

    def test_service_ids_roundtrip(self):
        """IDS Service = """
        self.node_service_handler.set_ids_info(
            hw_rev=1, sw_rev=1
        )

        request = CANAeroFrame.build(
            can_id=0x01,
            node_id=0x01,
            data_type=DataType.NODATA,
            service_code=int(ServiceCode.IDS),
            message_code=0x01,
            values=()
        )

        # Store the request in the fake recorder class
        self.node_service_handler.on_request(request)

        response = self.fake_recorder.last
        self.assertIsNotNone(response)
        self.assertEqual(response.node_id, 0x01)
        # Responses are always 1 more than the request
        self.assertEqual(response.can_id, 0x02)
        # Responses do not always have the same dt as the request
        self.assertEqual(response.data_type, DataType.UCHAR4)
        self.assertEqual(response.service_code, int(ServiceCode.IDS))
        self.assertEqual(response.data, bytes([1, 1, 0, 0]))

    def test_css_ack(self):
        request = CANAeroFrame.build(
            can_id=0x02,
            node_id=0x01,
            data_type=DataType.NODATA,
            service_code=int(ServiceCode.CSS),
            message_code=2
        )
        self.node_service_handler.on_request(request)
        response = self.fake_recorder.last
        self.assertIsNotNone(response)
        self.assertEqual(response.can_id, 0x03)
        self.assertEqual(response.service_code, int(ServiceCode.CSS))
        self.assertEqual(response.message_code, 2)

    def test_nss_and_nts(self):
        for service_code in [ServiceCode.NSS, ServiceCode.NIS]:
            req = CANAeroFrame.build(
                can_id=0x01,
                node_id=0x01,
                data_type=DataType.NODATA,
                service_code=int(service_code),
                message_code=1
            )
            self.node_service_handler.on_request(req)
            response = self.fake_recorder.last
            self.assertIsNotNone(response)
            self.assertEqual(response.node_id, 0x01)
            self.assertEqual(response.can_id, 0x02)
            self.assertEqual(response.service_code, int(service_code))


if __name__ == '__main__':
    unittest.main()
