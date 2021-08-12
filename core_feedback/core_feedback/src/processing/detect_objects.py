import numpy as np
import scipy
import cv2

def detect_objects(depth, cam_model, thresh=1, kernel=20, semanticImg = None, 
                   semanticMap = None, semanticLabels = None):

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
    for label in range(1, num_labels):

        # object idx
        idx = np.where(np.logical_and(np.logical_and(img == label, depth != 0), 
                                      depth <= thresh*1000))

        # object pixel
        mean_x = int(np.mean(idx[0]))
        mean_y = int(np.mean(idx[1]))
        pixel = np.array([mean_x, mean_y])

        # object distance
        dist = np.min(depth[idx])

        # object position
        ray = np.asarray(cam_model.projectPixelTo3dRay(pixel))
        position = ray*dist/1000.0

        # object type
        if (semanticImg is not None) and (semanticMap is not None) and \
           (semanticLabels is not None):
            unique = np.unique(semanticImg[idx], return_counts=True)
            typeId = unique[0][np.argmax(unique[1])]
            if typeId == 0:
                type = "unknown"
            else:
                type = semanticLabels[typeId]
        else:
            type = "unknown"

        # add object
        objects.append((pixel, dist, position, type))

    return objects, processed_img