# Synthetic UART status register

Source ID: SYS-UART-001

The fictional BitToAgent UART has a `STATUS` register. Bit 0, `RX_READY`, is 1 when the receive buffer contains a byte. Bit 1, `OVERRUN`, is 1 when incoming data arrived before the prior byte was read. A value of `0x03` therefore indicates both `RX_READY` and `OVERRUN` in this fixture.

This register is invented for testing and does not describe physical hardware.
