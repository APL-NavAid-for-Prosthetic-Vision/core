import numpy as np
import cv2
from core.Implant import Implant

#
# NOTE: roscore must be running to create an instance of Implant
#       due to Implant needing user_cfg parameters from ROS
#

if __name__ == "__main__":

    implant = Implant()

    img = np.zeros([480,848,3], dtype=np.uint8)
    img2 = implant.draw_roi_on_image(img)
    
    cv2.imshow("tmp", img2)
    cv2.waitKey()
