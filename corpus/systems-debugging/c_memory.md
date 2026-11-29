# Synthetic C memory debugging scenario

Source ID: SYS-C-MEM-001

In this synthetic example, a function allocates a buffer and returns without releasing it. Repeated calls leave the allocated memory unreachable. A matching call to `free` is needed after the last use of the buffer, provided ownership has not been transferred. Accessing the buffer after it has been freed is a use-after-free error.

This example is a teaching fixture, not a diagnosis of a real program. Actual ownership and lifetime depend on the program's contract.
