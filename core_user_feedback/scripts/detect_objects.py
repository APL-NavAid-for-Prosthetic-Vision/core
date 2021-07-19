import numpy as np
import cv2

def detect_objects(depth, thresh=1, kernel=20):

    # Thresholding
    img = np.zeros_like(depth, dtype=np.uint8)
    img[depth <= thresh*1000] = 255
    img[depth == 0] = 0
    img[depth > thresh*1000] = 0 

    # Morphological Operations
    k = np.ones((kernel,kernel),np.uint8)
    img = cv2.morphologyEx(img, cv2.MORPH_CLOSE, k)
    processed_img = cv2.morphologyEx(img, cv2.MORPH_OPEN, k)

    # Connected Components
    num_labels, img = cv2.connectedComponents(processed_img)

    # Object Positions & Distances
    objects = []
    dists = []
    for label in range(1, num_labels):
        idx = np.where(img == label)
        mean_x = int(np.mean(idx[0]))
        mean_y = int(np.mean(idx[1]))
        min_dist = np.min(depth[np.logical_and(np.logical_and(img == label, 
                                                              depth != 0), 
                                                              depth <= thresh*1000)])
        objects.append((mean_x, mean_y))
        dists.append(min_dist)

    return objects, dists, processed_img