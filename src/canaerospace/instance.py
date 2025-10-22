from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable, Optional, Any

from . import CANAeroFrame
from .datatypes import unpack
from .driver import CANFrame, CANFilterConfig, CAN_MASK_STDID, CANFlag
from .enums import MessageGroupID
from .frame import CANASMessage, CANASMessageData
from .types import (
    CANAeroConfig,
    ParamSubscription,
    ParamAdvertisement,
    ServiceSubscription,
    ParamCallbackArgs,
    ServicePollArgs,
    ServiceRequestArgs,
    ServiceResponseArgs,
    HookArgs,
    service_channel_to_message_id,
    TimestampFn
)
from .constants import BROADCAST_NODE_ID


@dataclass
class CANAerospaceInstance:
    config: CANAeroConfig

    last_service_ts: int = 0
    _service_subs: dict[int, ServiceSubscription] = field(default_factory=dict)
    _param_subs: dict[int, ParamSubscription] = field(default_factory=dict)
    _param_advs: dict[int, ParamAdvertisement] = field(default_factory=dict)

    def update_timestamp(self, iface: int, frame: Optional[CANFrame], timestamp: int):
        self.config.timestamp = TimestampFn(timestamp)
        # @TODO Migrate core.c canasUpdate()

    def send(self, iface: int, frame: CANFrame) -> int:
        return self.config.bus.send(iface, frame)

    def set_filters(self, iface: int, filters: list[CANFilterConfig]) -> int:
        return self.config.bus.set_filters(iface, filters)

    def _issue_message_hook_callback(self, iface: int, message_id: int, message: CANASMessage, redundant_channel: int, timestamp_usec: int):
        if self.config.hook is None:
            return

        args = HookArgs(iface=iface, message=message, message_id=message_id,
                        redund_channel_id=redundant_channel, timestamp_usec=timestamp_usec)
        self.config.hook(args)

    def param_subscribe(self, msg_id: int, redund_chan_count: int, callback: Optional[Callable[[ParamCallbackArgs], None]], callback_arg: Optional[Any] = None):
        from .core import MessageGroup  # Local import to avoid circular dependency

        if MessageGroup.detect_message_group_id_from_id(msg_id) != MessageGroupID.PARAMETER:
            raise ValueError("Bad message ID for parameter subscription")
        if redund_chan_count < 1:
            raise ValueError("Redundancy channel count must be at least 1")
        if msg_id in self._param_subs:
            raise ValueError(f"Subscription for message ID {
                             msg_id} already exists")

        sub = ParamSubscription(
            message_id=msg_id,
            redund_count=redund_chan_count,
            callback=callback,
            callback_arg=callback_arg
        )

        self._param_subs[msg_id] = sub

    def param_advertise(self, msg_id: int, interlaced: bool):
        from .core import MessageGroup, ALL_IFACES  # Local import

        if MessageGroup.detect_message_group_id_from_id(msg_id) != MessageGroupID.PARAMETER:
            raise ValueError("Bad message ID for parameter advertisement")
        if msg_id in self._param_advs:
            raise ValueError(f"Advertisement for message ID {
                             msg_id} already exists")

        # Interlacing is only enabled if we have more than one interface
        if self.config.iface_count < 2:
            interlaced = False

        adv = ParamAdvertisement(
            message_id=msg_id,
            interlacing_next_iface=0 if interlaced else ALL_IFACES
        )

        self._param_advs[msg_id] = adv

    def _generic_send(self, iface: int, msg_id: int, msg_group: MessageGroupID, message: CANASMessage) -> int:
        from .core import ALL_IFACES, REDUND_CHAN_MULT  # Local import

        # Construct CAN ID
        can_id = msg_id & CAN_MASK_STDID
        if msg_group == MessageGroupID.PARAMETER and self.config.redundant_channel_id:
            can_id |= (self.config.redundant_channel_id *
                       REDUND_CHAN_MULT) | CANFlag.EFF.value()
        elif msg_group == MessageGroupID.SERVICE and self.config.redundant_channel_id == 0:  # Services use redundancy channel 0
            can_id |= (0 * REDUND_CHAN_MULT) | CANFlag.EFF.value()

        # Create CANAeroFrame
        aero_frame = CANAeroFrame.build(
            can_id=can_id,
            node_id=message.node_id,
            data_type=message.data.type,
            service_code=message.service_code,
            message_code=message.message_code,
            values=unpack(message.data.type, message.data.data),
        )

        # Send the frame
        if iface == ALL_IFACES:
            sent_successfully = False
            for i in range(self.config.iface_count):
                send_result = self.send(i, aero_frame.can_frame)
                if send_result == 1:
                    sent_successfully = True
            return 0 if sent_successfully else -1  # -1 for driver error
        else:
            send_result = self.send(iface, aero_frame.can_frame)
            return 0 if send_result == 1 else -1  # -1 for driver error

    def param_publish(self, msg_id: int, data: CANASMessageData, service_code: int) -> int:
        from .core import MessageGroup, ALL_IFACES  # Local import

        if MessageGroup.detect_message_group_id_from_id(msg_id) != MessageGroupID.PARAMETER:
            raise ValueError("Bad message ID for parameter publication")

        adv = self._param_advs.get(msg_id)
        if adv is None:
            raise ValueError(f"Message ID {msg_id} is not advertised")

        iface = ALL_IFACES
        if adv.interlacing_next_iface != ALL_IFACES:
            iface = adv.interlacing_next_iface
            adv.interlacing_next_iface += 1
            if adv.interlacing_next_iface >= self.config.iface_count:
                adv.interlacing_next_iface = 0

        message = CANASMessage(
            can_id=msg_id,  # This will be overwritten in _generic_send
            node_id=self.config.node_id,
            service_code=service_code,
            message_code=adv.message_code,
            data=data
        )
        adv.message_code += 1

        return self._generic_send(iface, msg_id, MessageGroupID.PARAMETER, message)

    def service_register(self, service_code: int, callback_poll: Optional[Callable[[ServicePollArgs], None]],
                         callback_request: Optional[Callable[[ServiceRequestArgs], None]],
                         callback_response: Optional[Callable[[ServiceResponseArgs], None]], pstate: Optional[Any] = None):
        if service_code in self._service_subs:
            raise ValueError(f"Service with code {
                             service_code} is already registered")

        sub = ServiceSubscription(
            service_code=service_code,
            history_len=self.config.service_frame_hist_len,
            pstate=pstate,
            callback_poll=callback_poll,
            callback_request=callback_request,
            callback_response=callback_response
        )

        self._service_subs[service_code] = sub

    def service_unregister(self, service_code: int):
        if service_code not in self._service_subs:
            raise ValueError(f"Service with code {
                             service_code} is not registered")
        del self._service_subs[service_code]

    def service_get_state(self, service_code: int) -> Optional[Any]:
        sub = self._service_subs.get(service_code)
        if sub is None:
            raise ValueError(f"Service with code {
                             service_code} is not registered")
        return sub.pstate

    def service_set_state(self, service_code: int, pstate: Optional[Any]):
        sub = self._service_subs.get(service_code)
        if sub is None:
            raise ValueError(f"Service with code {
                             service_code} is not registered")
        sub.pstate = pstate

    def service_send_request(self, message: CANASMessage):
        from .core import ALL_IFACES

        if message.node_id == self.config.node_id:
            raise ValueError("Self-addressed service requests are not allowed")

        msg_id = service_channel_to_message_id(
            self.config.service_channel, True)
        return self._generic_send(ALL_IFACES, msg_id, MessageGroupID.SERVICE, message)

    def service_send_response(self, message: CANASMessage, service_channel: int):
        from .core import ALL_IFACES

        msg = message
        if msg.node_id == BROADCAST_NODE_ID:
            msg.node_id = self.config.node_id

        if msg.node_id != self.config.node_id:
            raise ValueError(
                "Usage of foreign Node ID in response is against specification.")

        msg_id = service_channel_to_message_id(service_channel, False)
        return self._generic_send(ALL_IFACES, msg_id, MessageGroupID.SERVICE, msg)
