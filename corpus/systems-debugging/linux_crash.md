# Synthetic Linux crash investigation

Source ID: SYS-LINUX-001

In this synthetic example, a Linux process receives SIGSEGV while dereferencing an invalid pointer. A core dump, when enabled and available, can contain process state useful for debugging. A debugger can inspect the stack trace and the pointer value, but a stack trace alone does not prove the root cause.

Core dump availability depends on system and application configuration. This example contains no real crash data.
