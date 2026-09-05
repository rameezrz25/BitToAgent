# Synthetic thread deadlock scenario

Source ID: SYS-THREAD-001

In this synthetic example, thread A holds mutex Alpha and waits for mutex Beta. Thread B holds mutex Beta and waits for mutex Alpha. Neither thread can proceed while both keep their first mutex, forming a deadlock. A consistent global lock acquisition order can prevent this particular circular wait when every relevant code path follows it.

Lock ordering is not a universal cure for all concurrency bugs; the complete locking design must be examined.
