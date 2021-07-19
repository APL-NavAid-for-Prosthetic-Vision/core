import numpy as np
import cv2

def remove_ground(image, semanticImg, semanticMap):

    # Find labels associated with ground
    ground_labels = []
    for i in range(len(semanticMap[0])):
        if semanticMap[0][i] == "ground":
            ground_labels.append(semanticMap[1][i])

    # Create ground mask
    d = np.where(np.array(ground_labels)[:, None] == semanticImg.ravel())[1]
    ground_idx = np.unravel_index(d, semanticImg.shape)

    # Remove ground
    image_out = np.zeros_like(image)
    image_out.data = image.data
    image_out[ground_idx] = 0

    return image_out