from __future__ import annotations
from dataclasses import dataclass
from typing import Callable, Dict, Optional
from .enums import DataType, ServiceCode
from .frame import CANAeroFrame


@dataclass
class IDSInfo:
    node_id: int
    hw_rev: int = 0
    sw_rev: int = 0
    identifier_distribution: int = 0
    header_type: int = 0


class NodeServiceHandler:

    def __init__(self, callback: Callable[[CANAeroFrame], None], node_id: int, channel_base: int = 0x080) -> None:
        self._callback = callback
        self._node_id = node_id
        self._channel_base = channel_base
        self._ids = IDSInfo(node_id=node_id)
        self._handlers: Dict[int, Callable[[CANAeroFrame], Optional[CANAeroFrame]]] = {
            int(ServiceCode.IDS): self._handle_ids,
            int(ServiceCode.NSS): self._handle_nss,
            int(ServiceCode.NIS): self._handle_nis,
            int(ServiceCode.CSS): self._handle_css,
            # @TODO Add the rest of the ServiceCodes in CANAS 17
        }

    def set_ids_info(self, *, hw_rev: int, sw_rev: int, identifier_distribution: int = 0, header_type: int = 0) -> None:
        self._ids.hw_rev = hw_rev & 0xFF
        self._ids.sw_rev = sw_rev & 0xFF
        self._ids.identifier_distribution = identifier_distribution & 0xFF
        self._ids.header_type = header_type & 0xFF

    def on_request(self, request: CANAeroFrame) -> None:
        fn = self._handlers.get(request.service_code)
        if fn is None:
            # @TODO Implement Logging and log this missing request handler
            return  # No handler for that service code
        resp = fn(request)
        if resp:
            self._callback(resp)

    @staticmethod
    def _reply(request: CANAeroFrame, *, data_type: DataType, service_code: int, message_code: int, payload: bytes) -> CANAeroFrame:
        """Build a reply frame for Services that require / use replies"""
        return CANAeroFrame(
            can_id=request.can_id + 1,
            node_id=request.node_id,
            data_type=data_type,
            service_code=service_code,
            message_code=message_code,
            data=payload
        )

    def _handle_ids(self, request: CANAeroFrame) -> CANAeroFrame:
        payload = bytes([self._ids.hw_rev, self._ids.sw_rev,
                        self._ids.identifier_distribution, self._ids.header_type])
        return self._reply(
            request=request,
            data_type=DataType.UCHAR4,
            service_code=int(ServiceCode.IDS),
            message_code=request.message_code,
            payload=payload)

    def _handle_nss(self, request: CANAeroFrame) -> CANAeroFrame:
        return self._reply(
            request=request,
            data_type=DataType.NODATA,
            service_code=int(ServiceCode.NSS),
            message_code=request.message_code,
            payload=b"\0x00\0x00\0x00\0x00"  # NSS does not return data
        )

    def _handle_dds(self, request: CANAeroFrame) -> CANAeroFrame:
        return self._reply(
            request=request,
            data_type=DataType.LONG,
            service_code=int(ServiceCode.DDS),
            message_code=request.message_code,
            payload=b"\0x00\0x00\0x00\0x00"  # The response can be -2, -1, 0, 1 as per CANAS 17
        )

    def _handle_dus(self, request: CANAeroFrame) -> CANAeroFrame:
        return self._reply(
            request=request,
            data_type=DataType.LONG,
            service_code=int(ServiceCode.DUS),
            message_code=request.message_code,
            payload=b"\0x00\0x00\0x00\0x00"  # Response can be -1, 0 as per CANAS 17
        )

    def _handle_scs(self, request: CANAeroFrame) -> CANAeroFrame:
        return self._reply(
            request=request,
            data_type=request.data_type,
            service_code=int(ServiceCode.SCS),
            message_code=request.message_code,
            payload=b"\0x00\0x00\0x00\0x00"  # Response is user defined
        )

    def _handle_css(self, request: CANAeroFrame) -> CANAeroFrame:
        return self._reply(
            request=request,
            data_type=DataType.NODATA,
            service_code=int(ServiceCode.CSS),
            message_code=request.message_code,
            payload=b"\0x00\0x00\0x00\0x00"
        )

    def _handle_tis(self, request: CANAeroFrame) -> CANAeroFrame:
        return self._reply(
            request=request,
            data_type=DataType.NODATA,
            service_code=int(ServiceCode.TIS),
            message_code=0,
            payload=b"\0x00\0x00\0x00\0x00"  # No Data
        )

    def _handle_fps(self, request: CANAeroFrame) -> CANAeroFrame:
        return self._reply(
            request=request,
            data_type=DataType.NODATA,
            service_code=int(ServiceCode.FPS),
            message_code=0,  # 0 OK, -3 = invalid security code
            payload=b"\0x00\0x00\0x00\0x00"  # No Data
        )

    def _handle_sts(self, request: CANAeroFrame) -> CANAeroFrame:
        return self._reply(
            request=request,
            data_type=DataType.NODATA,
            service_code=int(ServiceCode.STS),
            message_code=0,
            payload=b"\0x00\0x00\0x00\0x00"  # No Data
        )

    def _handle_fss(self, request: CANAeroFrame) -> CANAeroFrame:
        return self._reply(
            request=request,
            data_type=DataType.NODATA,
            service_code=int(ServiceCode.FSS),
            message_code=0,  # 0 OK, -6 out of range
            payload=b"\0x00\0x00\0x00\0x00"  # No Data
        )

    def _handle_tcs(self, request: CANAeroFrame) -> CANAeroFrame:
        return self._reply(
            request=request,
            data_type=request.data_type,
            service_code=int(ServiceCode.TCS),
            message_code=request.message_code,
            payload=b"\0x00\0x00\0x00\0x00"  # No Data
        )

    def _handle_bss(self, request: CANAeroFrame) -> CANAeroFrame:
        return self._reply(
            request=request,
            data_type=DataType.NODATA,
            service_code=int(ServiceCode.BSS),
            message_code=-1,  # Only returned when it fails
            payload=b"\0x00\0x00\0x00\0x00"  # No Data
        )

    def _handle_nis(self, request: CANAeroFrame) -> CANAeroFrame:
        return self._reply(
            request=request,
            data_type=DataType.NODATA,
            service_code=int(ServiceCode.NIS),
            message_code=0,  # 0 OK, -6 out of range
            payload=b"\0x00\0x00\0x00\0x00"  # No Data
        )

    def _handle_mis(self, request: CANAeroFrame) -> CANAeroFrame:
        return self._reply(
            request=request,
            data_type=request.data_type,
            service_code=int(ServiceCode.MIS),
            message_code=request.message_code,
            payload=b"\0x00\0x00\0x00\0x00"  # No Data
        )

    def _handle_mcs(self, request: CANAeroFrame) -> CANAeroFrame:
        return self._reply(
            request=request,
            data_type=request.data_type,
            service_code=int(ServiceCode.MCS),
            message_code=request.message_code,
            payload=b"\0x00\0x00\0x00\0x00"  # No Data
        )

    def _handle_dss(self, request: CANAeroFrame) -> CANAeroFrame:
        return self._reply(
            request=request,
            data_type=DataType.NODATA,
            service_code=int(ServiceCode.DIS),
            message_code=0,  # 0 OK, -6 out of range
            payload=b"\0x00\0x00\0x00\0x00"
        )
