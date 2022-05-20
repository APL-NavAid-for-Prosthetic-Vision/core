
# #
# # Question: what happens when queue fills up, does it stop
# #           receiving new data or does new data replace the old data?
# #
# # Answer: queue doesn't change once full and new data is ignored 
# #
# from queue import Queue
# test_queue = Queue(3)
# for i in range(0,10):
#     try:
#         test_queue.put_nowait(i)
#     except Exception:
#         continue
# for i in range(0, test_queue.qsize()):


# #
# # Question: what happens when deque fills up, does it stop
# #           receiving new data or does new data replace the old data?
# #
# # Answer: deque replaces old data with new
# #
# from collections import deque
# test_queue = deque(maxlen=3)
# for i in range(0,10):
#     test_queue.appendleft(i)
#     # try:
#     #     test_queue.append(i)
#     # except Exception:
#     #     continue
# print(f"len(test_queue): {len(test_queue)}")
# for i in range(0, len(test_queue)):
#     print(f"test_queue[{i}]: {test_queue.pop()}")

from enum import Enum

class HapticMode(Enum):
    TARGET_LANDMARK = 1
    PATH_FOLLOWING = 2
a = HapticMode.TARGET_LANDMARK
if a is HapticMode.TARGET_LANDMARK:
    print("True")
else:
    print("False")
    