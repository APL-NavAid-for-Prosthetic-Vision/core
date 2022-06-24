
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


# from enum import Enum
# class HapticMode(Enum):
#     TARGET_LANDMARK = 1
#     PATH_FOLLOWING = 2
# a = HapticMode.TARGET_LANDMARK
# if a is HapticMode.TARGET_LANDMARK:
#     print("True")
# else:
#     print("False")


# # numpy logical indexing
# import numpy as np
# x = np.array([[1,2,3],[4,5,6],[7,8,9]])
# print("x")
# print(x)
# idx1 = np.where((x > 3) & (x < 6))
# x1 = x[idx1]
# print("idx1")
# print(idx1)
# print("x1")
# print(x1)
# idx2 = np.where((x > 3) & (x < 6) | (x == 8))
# x2 = x[idx2]
# print("idx2")
# print(idx2)
# print("x2")
# print(x2)
# x2b = x[(x>3) & (x<6) | (x==8)]
# print("x2b")
# print(x2b)
# x3 = x.copy()
# x3[(x>3) & (x<6)] = 0
# print("x3")
# print(x3)
# # # this doesn't work (must use parens)
# # idx3 = np.where((x > 3) & (x < 6) | x == 8)
# # x3 = x[idx3]
# # print("idx3")
# # print(idx3)
# # print("x3")
# # print(x3)

# matching from set
import numpy as np
labels = [1,2]
labels_2d = np.array(labels)[:,None]
img = np.array([[1,1,1],[2,2,2],[3,3,3],[1,2,3]])
r1 = np.where(labels_2d == img.ravel())
print(f"labels {labels}")
print(f"labels_2d {labels_2d}")
print(f"img \n{img}")
print(f"img.ravel() \n{img.ravel()}")
print(f"r1 \n{r1}")

#flat_idx = np.where(np.array(ground_labels)[:, None] == semanticImg.ravel())[1]
#ground_idx = np.unravel_index(flat_idx, semanticImg.shape)
